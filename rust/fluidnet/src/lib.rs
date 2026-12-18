//! fluidnet: batched network fluid simulator (design spec sections 5 and 8).
//!
//! `sim` holds the integrator, `companies` the Stage 19 synthetic company panels and `rng` the
//! seeded random streams. With the `python` feature (maturin turns it on) this file adds the
//! Python module `fluidnet` with `simulate_batch` and `company_panel`.

pub mod companies;
pub mod rng;
pub mod sim;

#[cfg(feature = "python")]
mod python {
    use ndarray::{ArrayView, ArrayViewD, Axis, Dimension, IxDyn};
    use numpy::{AllowTypeChange, IntoPyArray, PyArray3, PyArray4, PyArrayLikeDyn};
    use std::collections::HashMap;

    use pyo3::exceptions::PyValueError;
    use pyo3::prelude::*;
    use pyo3::types::PyDict;

    use crate::companies::{self, PanelParams};
    use crate::sim::{self, Drag, Inputs, Params, Scalars, SimConfig};

    type ArrayArg<'py> = PyArrayLikeDyn<'py, f64, AllowTypeChange>;
    type Rollout<'py> = (
        Bound<'py, PyArray3<f64>>,
        Bound<'py, PyArray3<f64>>,
        Option<Bound<'py, PyArray4<f64>>>,
    );

    fn value_error(message: String) -> PyErr {
        PyValueError::new_err(message)
    }

    /// One array argument: its shape without the batch axis, and a view that always has one.
    struct Arg<'a> {
        rest: Vec<usize>,
        own_batch: Option<usize>,
        view: ArrayViewD<'a, f64>,
    }

    impl<'a> Arg<'a> {
        fn new(name: &str, array: &'a ArrayArg, rest: &[usize]) -> PyResult<Self> {
            let view = array.as_array();
            let shape = view.shape().to_vec();
            let has_batch = shape.len() == rest.len() + 1;
            if !(shape.len() == rest.len() || has_batch)
                || shape[shape.len() - rest.len()..] != *rest
            {
                return Err(value_error(format!(
                    "{name} has shape {shape:?}; expected {rest:?}, optionally with a leading batch axis"
                )));
            }
            let own_batch = has_batch.then(|| shape[0]);
            let view = if has_batch {
                view
            } else {
                view.insert_axis(Axis(0))
            };
            Ok(Arg {
                rest: rest.to_vec(),
                own_batch,
                view,
            })
        }

        /// The view broadcast to `(batch, rest...)` (stride 0 along the batch for a shared input).
        fn batched<D: Dimension>(&self, batch: usize) -> ArrayView<'_, f64, D> {
            let mut shape = vec![batch];
            shape.extend_from_slice(&self.rest);
            self.view
                .broadcast(IxDyn(&shape))
                .expect("batch sizes checked")
                .into_dimensionality::<D>()
                .expect("rank checked")
        }

        /// One value per batch member, for a scalar parameter.
        fn per_member(&self, batch: usize) -> Vec<f64> {
            self.batched::<ndarray::Ix1>(batch).to_vec()
        }
    }

    fn optional<'a>(
        name: &str,
        array: &'a Option<ArrayArg>,
        rest: &[usize],
    ) -> PyResult<Option<Arg<'a>>> {
        array.as_ref().map(|a| Arg::new(name, a, rest)).transpose()
    }

    /// The length of axis `from_end` (counted from the last axis) of an argument of rank `rank`
    /// or `rank + 1`.
    fn axis_len(name: &str, array: &ArrayArg, rank: usize, from_end: usize) -> PyResult<usize> {
        let shape = array.as_array().shape().to_vec();
        if shape.len() != rank && shape.len() != rank + 1 {
            return Err(value_error(format!(
                "{name} must have {rank} axes, or {} with a leading batch axis; got shape {shape:?}",
                rank + 1
            )));
        }
        Ok(shape[shape.len() - 1 - from_end])
    }

    /// Simulate a batch of network fluid rollouts (design spec section 5).
    ///
    /// Units: time in quarters; densities are stocks over GDP; flows are quarterly amounts over
    /// GDP (like Z.1 ``FU / Y``). Row ``t`` of every time-indexed input is what the law uses while
    /// simulating quarter ``t`` (lag it yourself, e.g. pass ``X_{t-1}`` in row ``t``).
    ///
    /// Shapes are given without the batch axis. Every array may carry a leading batch axis of
    /// length ``B``; one without it is shared by all members. ``B`` comes from the arrays that
    /// carry it (they must agree) or from ``batch`` (default 1). ``N`` nodes (8 sectors; the
    /// slack node is not simulated), ``T`` quarters, ``K`` potential contenders.
    ///
    /// Inputs:
    ///     rho0 (N,): density at the end of the quarter before the first simulated one.
    ///     source (T, N): source ``S``, quarterly amount.
    ///     dilution (T,): GDP dilution ``g_t = (Y_t - Y_{t-1}) / Y_t``.
    ///     conductance (T, N, N): ``c_ij >= 0``, symmetric, per quarter; diagonal ignored.
    ///     x_phi (T, N, K): exogenous potential contenders ``X`` (with ``beta``).
    ///     strain (T, N, N): antisymmetric edge strain driving the memory ``M``; diagonal
    ///         ignored.
    ///     temperature (T, N): node temperature ``T_i >= 0``; edge noise is
    ///         ``sqrt(2 c_ij Tbar_ij h) xi_ij`` per sub-step with ``Tbar_ij = (T_i + T_j) / 2``
    ///         and ``xi_ji = -xi_ij``, using the base ``c_ij`` (not the drag-adjusted
    ///         conductance). ``None`` means no noise.
    ///
    /// Parameters:
    ///     alpha (N,): baseline potentials (only differences matter).
    ///     kappa (): feedback in ``phi_i = alpha_i + kappa rho_{i,t-1} + beta . X_{t,i}``; sign
    ///         free.
    ///     beta (K,): contender weights.
    ///     tau (): inertia ``tau dq/dt + q = Q_eq``, quarters, ``>= 0`` (0: ``q = Q_eq``).
    ///     curl (N, N): Onsager circulation ``W_ij = -W_ji`` added to ``Q_eq``, per quarter;
    ///         diagonal ignored.
    ///     mem_gain (), mem_tau (): ``Q_eq += mem_gain * Mbar``, ``Mbar`` the exact sub-step
    ///         average of ``M`` with ``mem_tau dM/dt + M = strain[t]`` (``mem_tau >= 0``,
    ///         quarters); ``mem_tau = 0`` gives ``Mbar = strain[t]`` from the first sub-step.
    ///     drag: "linear" (``q = d``), "forchheimer" (``q + drag_beta |q| q = d``) or
    ///         "carreau" (``q mu(|q|) = d``, ``mu(x) = 1/r + (1 - 1/r)(1 + (x/x_c)^2)^((n-1)/2)``
    ///         with ``r = carreau_ratio >= 1``, ``x_c = carreau_scale > 0``,
    ///         ``n = carreau_index`` in [0, 1]: conductance between ``c`` and ``r c``),
    ///         where ``d = c_ij (phi_j - phi_i)`` is the Darcy flux into ``i``.
    ///     substeps: sub-steps per quarter (``h = 1 / substeps``).
    ///     seed: member ``b`` draws from a stream fixed by ``(seed, b)`` alone.
    ///     return_edges: also return the quarterly edge amounts.
    ///
    /// Scalar parameters (shape ``()``, or ``(B,)`` for one value per member) default to 0, except
    /// ``carreau_ratio = carreau_scale = carreau_index = 1`` (no thinning).
    ///
    /// The Darcy target of quarter ``t`` (``phi`` from the start-of-quarter density ``rho_{t-1}``,
    /// ``c`` and ``X`` from row ``t``) is held for the whole quarter; sub-steps only resolve
    /// ``tau``, memory and noise, so the Darcy rung does not depend on ``substeps``. Dilution is
    /// applied once, so ``rho_t = rho_{t-1} - J_t + S_t - g_t rho_{t-1}`` holds exactly. The edge
    /// flux starts at the first sub-step's ``Q_eq`` and the memory at ``strain[0]``.
    ///
    /// Returns:
    ///     stocks (B, T, N): end-of-quarter densities ``rho_t``.
    ///     inflows (B, T, N): ``J_t``, total net inflow over quarter ``t`` (sums to 0 over nodes).
    ///     edge_flows (B, T, N, N) or None: amount into ``i`` from ``j`` over quarter ``t``.
    ///
    /// Runs the members in parallel with the GIL released.
    #[pyfunction]
    #[pyo3(signature = (
        rho0, source, dilution, conductance, alpha, *,
        kappa=None, x_phi=None, beta=None, tau=None, curl=None, strain=None,
        mem_gain=None, mem_tau=None, temperature=None, drag="linear", drag_beta=None,
        carreau_ratio=None, carreau_scale=None, carreau_index=None,
        substeps=16, seed=0, batch=None, return_edges=false,
    ))]
    #[allow(clippy::too_many_arguments)]
    fn simulate_batch<'py>(
        py: Python<'py>,
        rho0: ArrayArg<'py>,
        source: ArrayArg<'py>,
        dilution: ArrayArg<'py>,
        conductance: ArrayArg<'py>,
        alpha: ArrayArg<'py>,
        kappa: Option<ArrayArg<'py>>,
        x_phi: Option<ArrayArg<'py>>,
        beta: Option<ArrayArg<'py>>,
        tau: Option<ArrayArg<'py>>,
        curl: Option<ArrayArg<'py>>,
        strain: Option<ArrayArg<'py>>,
        mem_gain: Option<ArrayArg<'py>>,
        mem_tau: Option<ArrayArg<'py>>,
        temperature: Option<ArrayArg<'py>>,
        drag: &str,
        drag_beta: Option<ArrayArg<'py>>,
        carreau_ratio: Option<ArrayArg<'py>>,
        carreau_scale: Option<ArrayArg<'py>>,
        carreau_index: Option<ArrayArg<'py>>,
        substeps: usize,
        seed: u64,
        batch: Option<usize>,
        return_edges: bool,
    ) -> PyResult<Rollout<'py>> {
        let drag = Drag::parse(drag).map_err(value_error)?;
        let n = axis_len("rho0", &rho0, 1, 0)?;
        let quarters = axis_len("source", &source, 2, 1)?;
        let k = match (&x_phi, &beta) {
            (Some(_), Some(beta)) => axis_len("beta", beta, 1, 0)?,
            (None, None) => 0,
            _ => {
                return Err(value_error(
                    "x_phi and beta go together: give both or neither".into(),
                ));
            }
        };

        let rho0 = Arg::new("rho0", &rho0, &[n])?;
        let source = Arg::new("source", &source, &[quarters, n])?;
        let dilution = Arg::new("dilution", &dilution, &[quarters])?;
        let conductance = Arg::new("conductance", &conductance, &[quarters, n, n])?;
        let alpha = Arg::new("alpha", &alpha, &[n])?;
        let x_phi = optional("x_phi", &x_phi, &[quarters, n, k])?;
        let beta = optional("beta", &beta, &[k])?;
        let strain = optional("strain", &strain, &[quarters, n, n])?;
        let temperature = optional("temperature", &temperature, &[quarters, n])?;
        let curl = optional("curl", &curl, &[n, n])?;
        let kappa = optional("kappa", &kappa, &[])?;
        let tau = optional("tau", &tau, &[])?;
        let mem_gain = optional("mem_gain", &mem_gain, &[])?;
        let mem_tau = optional("mem_tau", &mem_tau, &[])?;
        let drag_beta = optional("drag_beta", &drag_beta, &[])?;
        let carreau_ratio = optional("carreau_ratio", &carreau_ratio, &[])?;
        let carreau_scale = optional("carreau_scale", &carreau_scale, &[])?;
        let carreau_index = optional("carreau_index", &carreau_index, &[])?;

        let required = [&rho0, &source, &dilution, &conductance, &alpha];
        let optionals = [
            &x_phi,
            &beta,
            &strain,
            &temperature,
            &curl,
            &kappa,
            &tau,
            &mem_gain,
            &mem_tau,
            &drag_beta,
            &carreau_ratio,
            &carreau_scale,
            &carreau_index,
        ];
        let mut sizes: Vec<usize> = required.iter().filter_map(|a| a.own_batch).collect();
        sizes.extend(
            optionals
                .iter()
                .filter_map(|a| a.as_ref().and_then(|a| a.own_batch)),
        );
        sizes.extend(batch);
        let b = sizes.first().copied().unwrap_or(1);
        if sizes.iter().any(|&s| s != b) {
            return Err(value_error(format!(
                "batch sizes disagree: {sizes:?} (leading batch axes and `batch`)"
            )));
        }

        let defaults = Scalars::default();
        let column = |arg: &Option<Arg>, default: f64| match arg {
            Some(arg) => arg.per_member(b),
            None => vec![default; b],
        };
        let (kappa, tau) = (column(&kappa, defaults.kappa), column(&tau, defaults.tau));
        let (mem_gain, mem_tau) = (
            column(&mem_gain, defaults.mem_gain),
            column(&mem_tau, defaults.mem_tau),
        );
        let drag_beta = column(&drag_beta, defaults.drag_beta);
        let carreau_ratio = column(&carreau_ratio, defaults.carreau_ratio);
        let carreau_scale = column(&carreau_scale, defaults.carreau_scale);
        let carreau_index = column(&carreau_index, defaults.carreau_index);
        let scalars = (0..b)
            .map(|i| Scalars {
                kappa: kappa[i],
                tau: tau[i],
                mem_gain: mem_gain[i],
                mem_tau: mem_tau[i],
                drag_beta: drag_beta[i],
                carreau_ratio: carreau_ratio[i],
                carreau_scale: carreau_scale[i],
                carreau_index: carreau_index[i],
            })
            .collect();

        let inputs = Inputs {
            rho0: rho0.batched(b),
            source: source.batched(b),
            dilution: dilution.batched(b),
            conductance: conductance.batched(b),
            x_phi: x_phi.as_ref().map(|a| a.batched(b)),
            strain: strain.as_ref().map(|a| a.batched(b)),
            temperature: temperature.as_ref().map(|a| a.batched(b)),
        };
        let params = Params {
            alpha: alpha.batched(b),
            beta: beta.as_ref().map(|a| a.batched(b)),
            curl: curl.as_ref().map(|a| a.batched(b)),
            scalars,
        };
        let cfg = SimConfig {
            substeps,
            drag,
            seed,
            record_edges: return_edges,
        };
        let out = py
            .detach(|| sim::simulate_batch(&inputs, &params, &cfg))
            .map_err(value_error)?;
        Ok((
            out.stocks.into_pyarray(py),
            out.inflows.into_pyarray(py),
            out.edge_flows.map(|e| e.into_pyarray(py)),
        ))
    }

    /// Simulate a synthetic company panel for the Stage 19 calibration (company spec 5.1-5.3, 6.1).
    ///
    /// Company ``i`` in year ``t``::
    ///
    ///     I_t = a_t + rho I_{t-1} + gamma S_{t-1} + g(k_t P_{t-1}; beta) - payout P_{t-1} + e_t
    ///     k_t = c + c0 exp(-theta sigma_{t-1})
    ///     P_t = p_ar P_{t-1} + p_scale sqrt(1 - p_ar^2) u     (likewise S with s_ar, s_scale
    ///     R_t = P_t + 0.08                                     and e with e_ar, e_scale)
    ///
    /// ``a_t ~ N(0, year_sd)`` is shared by all companies; ``g`` solves ``x + beta |x| x = y``;
    /// every ``u`` is a unit-variance Student-t shock with ``t_df`` degrees of freedom (normal
    /// for ``t_df = inf``), so the scales are stationary standard deviations and the ``*_ar``
    /// lag-1 autocorrelations. ``sigma_{t-1}`` is the panel's ``sigma_prev``: sd (ddof 1) of the
    /// observed ``R`` of ``t-1`` and the consecutive observed years before it (at most ``t-3``;
    /// a masked year ends the walk) when that gives two or more (else of the latent ``R``). ``sp_corr`` is the correlation of the same-year innovations of ``S`` and ``P``
    /// (ruling R13; 0 leaves the draws unchanged). Companies are simulated every year after a
    /// burn-in; the mask only hides years.
    ///
    /// Inputs:
    ///     mask (companies, years) bool: the company-years observed. Include the years used only
    ///         as lags (a row's lagged values are NaN where the year before is masked).
    ///     params: dict of floats. Required: rho, gamma, p_ar, s_ar, e_ar (each in (-1, 1)),
    ///         t_df (>= 3, or inf), e_scale, p_scale, s_scale, year_sd (>= 0). Optional, 0 when
    ///         left out: c (Darcy, drag), beta (drag, >= 0), c0 and theta (viscosity; give c or
    ///         c0, not both), payout (>= 0, the pecking-order world), sp_corr (in
    ///         [-0.99, 0.99]). Unknown keys are refused.
    ///     seed: company ``i`` draws from the stream ``(seed, i + 1)``, the year levels from
    ///         ``(seed, 0)``.
    ///
    /// Returns a dict of float64 arrays (companies, years), NaN where ``mask`` is false:
    ///     I, S, P, R, and sigma (``sigma_t`` as ``panel._sigma`` forms it: sd of R over ``t``
    ///     and the consecutive observed years before it, at most ``t-2``; NaN with fewer than
    ///     two), so ``sigma[:, t - 1]`` is row ``t``'s ``sigma_prev``.
    #[pyfunction]
    #[pyo3(signature = (mask, params, seed))]
    fn company_panel<'py>(
        py: Python<'py>,
        mask: PyArrayLikeDyn<'py, bool>,
        params: HashMap<String, f64>,
        seed: u64,
    ) -> PyResult<Bound<'py, PyDict>> {
        let mask = mask.as_array();
        if mask.ndim() != 2 {
            return Err(value_error(format!(
                "mask must have 2 axes (companies, years); got shape {:?}",
                mask.shape()
            )));
        }
        let mask = mask
            .into_dimensionality::<ndarray::Ix2>()
            .expect("rank checked");
        let params = PanelParams::from_pairs(params.iter().map(|(k, v)| (k.as_str(), *v)))
            .map_err(value_error)?;
        let panel = py
            .detach(|| companies::company_panel(mask, &params, seed))
            .map_err(value_error)?;
        let out = PyDict::new(py);
        out.set_item("I", panel.inflow.into_pyarray(py))?;
        out.set_item("S", panel.own_cash.into_pyarray(py))?;
        out.set_item("P", panel.pull.into_pyarray(py))?;
        out.set_item("R", panel.ret.into_pyarray(py))?;
        out.set_item("sigma", panel.sigma.into_pyarray(py))?;
        Ok(out)
    }

    #[pymodule]
    fn fluidnet(m: &Bound<'_, PyModule>) -> PyResult<()> {
        m.add_function(wrap_pyfunction!(simulate_batch, m)?)?;
        m.add_function(wrap_pyfunction!(company_panel, m)?)?;
        Ok(())
    }
}
