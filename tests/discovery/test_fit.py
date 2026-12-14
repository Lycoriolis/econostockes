"""The flux ladder fits (rungs 1-4), the tau / common-factor test and the one-role rule.

Every recovery test plants a known law in a synthetic 246-quarter panel made by the Rust
simulator (`fluidnet.simulate_batch`) and fits it back with fixed seeds. The synthetic panels
need no Z.1 data. Noise level: the conservative edge noise of the simulator (temperature) is set
so that the noise variance of J equals the variance of its noise-free part (SNR 1, R^2 about
one half) unless a test says otherwise.
"""

import dataclasses
import inspect
import json

import fluidnet
import numpy as np
import pytest
from econostockes.discovery import fit_core, fit_roles, fit_rungs
from econostockes.discovery import fit as fit_module
from econostockes.discovery.contenders import ContenderSet, FitStandardization
from econostockes.discovery.fit import (
    ContenderEvidence,
    RungFit,
    darcy_inertia_filter,
    fit_rung1,
    fit_rung2,
    fit_rung3,
    fit_rung4,
    fit_temperature,
    identify_roles,
)
from econostockes.discovery.panel import ERAS, FIT_START, DiscoveryPanel, quarter_index, quarter_label

N = 8
OFF = ~np.eye(N, dtype=bool)
QUARTERS = [quarter_label(quarter_index(FIT_START) + k) for k in range(246)]
PHI_NAMES = ("gross_saving_gdp", "net_fin_worth_gdp", "leverage_ratio", "val_return_4q_lag")
C_NAMES = ("inv_spread", "pair_mass", "gravity")
L1 = 0.05      # penalties for every test, fixed before the recovery rates were looked at
# Rung-2 held-out gain needed to select a component: an uncalibrated working value for these
# tests, set after seeing that 0 selected null components. Stage 0 freezes the real one; the
# false-selection rate it gives is measured (not assumed) in test_rung2_false_selection_rates.
MIN_GAIN = 0.01
SLOTS = {**dict.fromkeys(PHI_NAMES, "phi"), **dict.fromkeys(C_NAMES, "c"),
         "gross_turnover_vol": "T", "val_return_4q_vol": "T", "credit_growth_3y": "strain"}


def ar1(rng, shape, phi, sd):
    """Stationary AR(1) along axis 0 with stationary standard deviation `sd`."""
    x = np.empty(shape)
    x[0] = rng.normal(scale=sd, size=shape[1:])
    for t in range(1, shape[0]):
        x[t] = phi * x[t - 1] + rng.normal(scale=sd * np.sqrt(1 - phi**2), size=shape[1:])
    return x


def centred(x):
    return (x - x.mean()) / x.std()


def make_panel(J8, rho, rho_prev, quarters=QUARTERS):
    t = len(quarters)
    zeros, ones = np.zeros((t, N)), np.ones(t)
    return DiscoveryPanel(
        quarters=list(quarters), sectors=[f"s{i}" for i in range(N)], rho=rho, rho_prev=rho_prev,
        J=np.column_stack([J8, -J8.sum(axis=1)]), S=zeros, g=np.zeros(t), Y=ones, spread=ones,
        continuity_residual=zeros, history_quarters=list(quarters), fl_assets=zeros,
        fl_liabilities=zeros, fu_assets=zeros, fu_liabilities=zeros, gross_saving=zeros,
        gdp_history=ones, Y_history=ones, spread_history=ones)


def make_contenders(standardized, slots, stds, first_valid=None, quarters=QUARTERS,
                    weights=None):
    first_valid = first_valid or {}
    return ContenderSet(
        quarters=list(quarters), standardized=standardized, raw=dict(standardized),
        slots={k: slots[k] for k in standardized},
        first_valid={k: first_valid.get(k, quarters[0]) for k in standardized},
        stats=FitStandardization(means=dict.fromkeys(standardized, 0.0),
                                 stds={k: stds.get(k, 1.0) for k in standardized}),
        weights=weights)


def world(seed, *, gs=0.5, lev=0.4, kappa=0.0, baseline_share=0.5, c_bar=0.002, snr=1.0, tau=0.0,
          ar1_error=None, curl=0.0, cycle=False, mem=0.0, mem_tau=0.0, drag="linear",
          drag_args=None, hot=0.0, x_in_c=0.0, x_in_phi=0.0):
    """A synthetic panel with a planted law, plus its truth.

    Planted by default: potential phi = alpha + gs * gross_saving + lev * leverage (two of the
    four potential contenders active; `kappa` plants the rho_{t-1} feedback) and conductance c = c_bar (share + (1 - share) * inv /
    mean(inv)) (one conductance contender active, plus the w_ij = 1 baseline). Options plant a
    circulation W (`curl`: sd of its node inflows relative to the sd of J; `cycle`: a pure
    divergence-free cycle instead), strain memory (`mem`: sd of its inflow with mem_tau = 0
    relative to the sd of J), inertia tau, a drag law, AR(1) measurement
    errors instead of edge noise (`ar1_error` = their autocorrelation), a temperature driven
    by gross_turnover_vol (`hot`: its share of the temperature), and a variable `x` offered both
    as a potential contender (`x_phi`) and as a conductance contender (`x_c`).
    """
    rng = np.random.default_rng(seed)
    t = len(QUARTERS)
    raw_x = {"gross_saving_gdp": rng.normal(size=N) + ar1(rng, (t, N), 0.9, 1.0),
             "leverage_ratio": rng.normal(size=N) + ar1(rng, (t, N), 0.9, 1.0),
             "val_return_4q_lag": ar1(rng, (t, N), 0.6, 1.0),
             "credit_growth_3y": ar1(rng, (t, N), 0.9, 1.0)}
    std = {k: centred(v) for k, v in raw_x.items()}
    spread = 2.0 * np.exp(ar1(rng, (t,), 0.95, 0.4))
    mass = rng.uniform(0.5, 5.0, size=N) * np.exp(ar1(rng, (t, N), 0.95, 0.05))
    inv = (1.0 / spread)[:, None, None] * OFF
    pair = np.sqrt(mass[:, :, None] * mass[:, None, :]) * OFF
    edges = {"inv_spread": inv, "pair_mass": pair, "gravity": pair * inv}
    turnover = rng.uniform(0.5, 2.0, size=N) * np.exp(ar1(rng, (t, N), 0.9, 0.5))
    nodes_t = {"gross_turnover_vol": turnover,
               "val_return_4q_vol": np.exp(ar1(rng, (t, N), 0.9, 0.5))}
    x = rng.normal(size=N) + ar1(rng, (t, N), 0.9, 1.0)
    x_std = centred(x)
    x_edge = np.exp(0.5 * (x_std[:, :, None] + x_std[:, None, :])) * OFF
    edges["x_c"] = x_edge
    for name in edges:
        edges[name] = edges[name] / edges[name][:, OFF].std()
    for name in nodes_t:
        nodes_t[name] = nodes_t[name] / nodes_t[name].std()

    inv_s = edges["inv_spread"]
    conductance = c_bar * (baseline_share * OFF
                           + (1 - baseline_share) * inv_s / inv_s[:, OFF].mean())
    if x_in_c:
        conductance = conductance + c_bar * x_in_c * edges["x_c"] / edges["x_c"][:, OFF].mean()
    alpha = rng.normal(scale=0.5, size=N)
    alpha -= alpha.mean()
    x_phi = np.stack([std["gross_saving_gdp"], std["leverage_ratio"], x_std], axis=-1)
    beta = np.array([gs, lev, x_in_phi])
    strain = std["credit_growth_3y"][:, None, :] - std["credit_growth_3y"][:, :, None]
    args = dict(rho0=rng.normal(size=N), source=rng.normal(scale=0.01, size=(t, N)),
                dilution=0.016 + rng.normal(scale=0.004, size=t), conductance=conductance,
                alpha=alpha, kappa=kappa, x_phi=x_phi, beta=beta, tau=tau, drag=drag,
                **(drag_args or {}))
    _, clean, _ = fluidnet.simulate_batch(**args)
    sd_j = clean[0].std()
    if mem:
        args.update(strain=strain, mem_gain=mem * sd_j / strain.sum(axis=2).std(), mem_tau=mem_tau)
    w = np.zeros((N, N))
    if curl:
        u = rng.normal(size=N)
        if cycle:   # a divergence-free cycle 0 -> 1 -> ... -> 7 -> 0: no node sees it
            for i in range(N):
                w[(i + 1) % N, i], w[i, (i + 1) % N] = 1.0, -1.0
        else:       # a gradient circulation W_ij = u_i - u_j: node inflows n (u_i - mean u)
            w = u[:, None] - u[None, :]
        inflow = w.sum(axis=1)
        w *= curl * sd_j / (inflow.std() if not cycle else 1.0)
        args["curl"] = w
    heat = None
    if ar1_error is None:
        base = (1 - hot) + hot * nodes_t["gross_turnover_vol"]
        node_c = conductance.sum(axis=2)
        unit = (node_c * base + np.einsum("tij,tj->ti", conductance, base)).mean()
        heat = base * sd_j**2 / (snr * unit)
        args["temperature"] = heat
    rho, inflows, _ = fluidnet.simulate_batch(**args, seed=seed)
    rho, inflows = rho[0], inflows[0]
    if ar1_error is not None:
        e = ar1(rng, (t, N), ar1_error, sd_j / np.sqrt(snr))
        inflows = inflows + e
    rho_prev = np.vstack([args["rho0"], rho[:-1]])
    std["net_fin_worth_gdp"] = centred(rho_prev)
    standardized = {**{k: std[k] for k in PHI_NAMES},
                    **{k: edges[k] for k in C_NAMES}, **nodes_t,
                    "credit_growth_3y": std["credit_growth_3y"]}
    stds = {"net_fin_worth_gdp": float(rho_prev.std())}
    phi = alpha + kappa * rho_prev + x_phi @ beta
    truth = dict(alpha=alpha, kappa=kappa, gs=gs, lev=lev, phi=phi, conductance=conductance, curl=w,
                 temperature=heat, sd_j=sd_j, x_std=x_std, x_edge=edges["x_c"])
    panel = make_panel(inflows, rho, rho_prev)
    return panel, standardized, stds, truth


def contender_set(standardized, stds, names, first_valid=None):
    return make_contenders({k: standardized[k] for k in names}, SLOTS, stds, first_valid)


def rung1(seed=0, n_bags=40, **kw):
    panel, std, stds, truth = world(seed, **kw)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES)
    fit = fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=n_bags, block_len=8,
                    rng=np.random.default_rng(seed + 100))
    return fit, panel, cs, truth


# --- the penalised solver -----------------------------------------------------------------------

def test_penalised_qp_matches_an_independent_bound_constrained_solve():
    """1/2 x'Hx - g'x + sum lam |x| with some coordinates >= 0, free unpenalised ones included."""
    from scipy import optimize

    rng = np.random.default_rng(0)
    for case in range(40):
        k = 6
        a = rng.normal(size=(30, k))
        a[:, 1] = a[:, 0] + 0.05 * rng.normal(size=30)        # near-collinear pair
        H, g = a.T @ a / 30, rng.normal(size=k)
        lam = np.where(rng.random(k) < 0.3, 0.0, rng.uniform(0.05, 1.0, size=k))
        nonneg = rng.random(k) < 0.4

        def objective(x):
            return 0.5 * x @ H @ x - g @ x + lam @ np.abs(x)

        def split(z):           # x = z+ - z-, z >= 0 (z- held at 0 where nonneg)
            x = z[:k] - z[k:]
            grad = H @ x - g
            return 0.5 * x @ H @ x - g @ x + lam @ (z[:k] + z[k:]), np.concatenate(
                [grad + lam, -grad + lam])

        bounds = [(0, None)] * k + [(0, 0) if nn else (0, None) for nn in nonneg]
        ref = optimize.minimize(split, np.zeros(2 * k), jac=True, method="L-BFGS-B",
                                bounds=bounds, options={"ftol": 1e-15, "gtol": 1e-12})
        x = fit_core.penalised_qp(H, g, lam, nonneg, np.zeros(k))
        assert (x[nonneg] >= 0).all()
        assert objective(x) <= ref.fun + 1e-9, case
        assert objective(x) >= ref.fun - 1e-6, case


# --- rung 1 -------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def planted_rung1():
    return rung1()


def test_rung1_recovers_two_active_potentials_and_one_conductance(planted_rung1):
    fit, *_ = planted_rung1
    inc = {name: ev.inclusion for name, ev in fit.contenders.items()}
    print("rung 1 inclusion:", {k: round(v, 3) for k, v in inc.items()})
    for active in ("gross_saving_gdp", "leverage_ratio", "inv_spread"):
        assert inc[active] >= 0.9, (active, inc)
    for null in ("net_fin_worth_gdp", "val_return_4q_lag", "pair_mass", "gravity"):
        assert inc[null] < 0.5, (null, inc)
    assert fit.contenders["gross_saving_gdp"].coefficient > 0
    assert fit.contenders["leverage_ratio"].coefficient > 0


def test_rung1_gauge_alpha_sum_zero_unit_potential_variance_and_nonnegative_conductance(planted_rung1):
    fit, panel, cs, _ = planted_rung1
    assert abs(sum(fit.alpha)) < 1e-12
    phi = np.asarray(fit.alpha)[None, :] + sum(
        fit.contenders[k].coefficient * cs[k] for k in PHI_NAMES)
    assert abs(phi.std() - 1.0) < 1e-9
    assert fit.baseline >= 0
    for name in C_NAMES:
        assert fit.contenders[name].coefficient >= 0
        assert min(fit.contenders[name].bag_coefficients) >= 0


def test_rung1_flux_scale_moves_only_the_conductance(planted_rung1):
    fit, panel, cs, _ = planted_rung1
    scaled = make_panel(10.0 * panel.J[:, :N], panel.rho, panel.rho_prev)
    again = fit_rung1(scaled, cs, l1_phi=L1, l1_c=L1, n_bags=2, block_len=8,
                      rng=np.random.default_rng(0))
    for name in PHI_NAMES:
        assert again.contenders[name].coefficient == pytest.approx(
            fit.contenders[name].coefficient, abs=1e-6)
    for name in C_NAMES:
        assert again.contenders[name].coefficient == pytest.approx(
            10.0 * fit.contenders[name].coefficient, rel=1e-6, abs=1e-12)


def test_rung1_reports_era_refits(planted_rung1):
    fit, *_ = planted_rung1
    assert fit.eras == [list(e) for e in ERAS]
    for name in ("gross_saving_gdp", "leverage_ratio"):
        ev = fit.contenders[name]
        assert len(ev.era_coefficients) == len(ev.era_t) == len(ev.era_effects) == 3
        assert all(c > 0 for c in ev.era_coefficients), (name, ev.era_coefficients)
        assert all(t > 2 for t in ev.era_t), (name, ev.era_t)


def test_rung1_recovers_planted_kappa_sign_and_size():
    """kappa = beta(net_fin_worth) / sd(rho): compared with the planted kappa in the gauge
    Var(phi) = 1, i.e. kappa / sd(planted phi). Planted at a level rung 1 detects (0.8;
    at 0.3 inclusion is about 0.4, see the task report). Tolerance +-50%, set beforehand."""
    panel, std, stds, truth = world(12, kappa=0.8, lev=0.0)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES)
    fit = fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=20, block_len=8,
                    rng=np.random.default_rng(12))
    gauge = truth["kappa"] / truth["phi"].std()
    print("kappa fitted", fit.kappa, "planted (gauge)", gauge,
          "inclusion", fit.contenders["net_fin_worth_gdp"].inclusion)
    assert fit.kappa > 0
    assert 0.5 * gauge < fit.kappa < 1.5 * gauge
    assert fit.kappa == pytest.approx(
        fit.contenders["net_fin_worth_gdp"].coefficient / stds["net_fin_worth_gdp"])


def test_baseline_conductance_uses_the_contender_set_weights():
    """One source of w: doubling w and the edge contenders that carry it only halves theta."""
    panel, std, stds, _ = world(0)
    unit = contender_set(std, stds, PHI_NAMES + C_NAMES)
    doubled = make_contenders({k: std[k] * (2.0 if SLOTS[k] == "c" else 1.0)
                               for k in PHI_NAMES + C_NAMES}, SLOTS, stds, weights=2.0 * OFF)
    a, b = (fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=1, block_len=8,
                      rng=np.random.default_rng(0)) for cs in (unit, doubled))
    assert b.weights == (2.0 * OFF).tolist()
    assert b.r2 == pytest.approx(a.r2, abs=1e-9)
    assert b.baseline == pytest.approx(a.baseline / 2, rel=1e-6)
    for name in PHI_NAMES:
        assert b.contenders[name].coefficient == pytest.approx(
            a.contenders[name].coefficient, abs=1e-7)
    for name in C_NAMES:
        assert b.contenders[name].coefficient == pytest.approx(
            a.contenders[name].coefficient / 2, rel=1e-6, abs=1e-12)


def test_bad_arguments_raise_clear_errors():
    panel, std, stds, _ = world(0)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES)
    rng = np.random.default_rng(0)
    with pytest.raises(ValueError, match="block_len"):
        fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=1, block_len=0, rng=rng)
    with pytest.raises(ValueError, match="n_bags"):
        fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=0, block_len=8, rng=rng)
    late = contender_set(std, stds, PHI_NAMES + C_NAMES, first_valid={"leverage_ratio": "1973Q1"})
    with pytest.raises(ValueError, match="era 1953Q3-1973Q4 keeps only 4 quarters"):
        fit_rung1(panel, late, l1_phi=L1, l1_c=L1, n_bags=1, block_len=8, rng=rng)
    with_strain = contender_set(std, stds, PHI_NAMES + C_NAMES + ("credit_growth_3y",),
                                first_valid={"credit_growth_3y": "1956Q1"})
    with pytest.raises(ValueError, match="n_folds"):
        fit_rung2(panel, with_strain, n_folds=1, min_gain=MIN_GAIN, n_bags=1, block_len=8,
                  rng=rng)
    no_spread = contender_set(std, stds, PHI_NAMES + ("pair_mass",))
    with pytest.raises(ValueError, match="inv_spread"):
        fit_rung4(panel, no_spread, alpha=0.05)


def test_rung1_result_is_plain_json(planted_rung1):
    fit, *_ = planted_rung1
    text = json.dumps(dataclasses.asdict(fit), allow_nan=False)
    assert json.loads(text)["contenders"]["inv_spread"]["slot"] == "c"


@pytest.mark.slow
def test_rung1_recovery_rates_over_seeds():
    rates = {name: [] for name in PHI_NAMES + C_NAMES}
    for seed in range(1, 6):
        fit, *_ = rung1(seed, n_bags=50)
        for name in rates:
            rates[name].append(fit.contenders[name].inclusion)
    print("rung 1 inclusion by seed:", {k: [round(v, 2) for v in r] for k, r in rates.items()})
    for active in ("gross_saving_gdp", "leverage_ratio", "inv_spread"):
        assert np.mean(rates[active]) >= 0.9, (active, rates[active])
    for null in ("net_fin_worth_gdp", "val_return_4q_lag", "pair_mass", "gravity"):
        assert np.mean(rates[null]) < 0.5, (null, rates[null])


# --- holdout hygiene ----------------------------------------------------------------------------

def test_fits_refuse_a_panel_with_holdout_quarters():
    quarters = QUARTERS[1:] + ["2015Q1"]
    panel, std, stds, _ = world(0)
    late = make_panel(panel.J[:, :N], panel.rho, panel.rho_prev, quarters)
    cs = make_contenders({k: std[k] for k in PHI_NAMES + C_NAMES}, SLOTS, stds, quarters=quarters)
    with pytest.raises(RuntimeError, match="holdout"):
        fit_rung1(late, cs, l1_phi=L1, l1_c=L1, n_bags=1, block_len=8,
                  rng=np.random.default_rng(0))
    for fitter in (fit_rung3, fit_rung4):
        with pytest.raises(RuntimeError, match="holdout"):
            fitter(late, cs, alpha=0.05)


def test_fit_module_loads_no_data():
    source = "".join(inspect.getsource(m) for m in (fit_module, fit_core, fit_rungs, fit_roles))
    for loader in ("load_discovery_panel", "load_z1", "load_fred", "z1io", "allow_holdout"):
        assert loader not in source


# --- temperature slot ---------------------------------------------------------------------------

def test_temperature_recovers_planted_turnover_volatility():
    panel, std, stds, _ = world(3, hot=0.8)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES + ("gross_turnover_vol", "val_return_4q_vol"),
                       first_valid={"gross_turnover_vol": "1954Q1"})
    r1 = fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=1, block_len=8,
                   rng=np.random.default_rng(1))
    heat = fit_temperature(panel, cs, r1, l1_T=L1, n_bags=40, block_len=8,
                           rng=np.random.default_rng(2))
    inc = {k: ev.inclusion for k, ev in heat.contenders.items()}
    print("temperature inclusion:", inc)
    assert heat.sample[0] == "1954Q1"
    assert inc["gross_turnover_vol"] >= 0.9
    assert inc["val_return_4q_vol"] < 0.5


def test_temperature_refuses_contenders_with_other_weights_than_rung1():
    panel, std, stds, _ = world(3)
    names = PHI_NAMES + C_NAMES + ("gross_turnover_vol",)
    unit = contender_set(std, stds, names)
    other = make_contenders({k: std[k] * (2.0 if SLOTS[k] == "c" else 1.0) for k in names},
                            SLOTS, stds, weights=2.0 * OFF)
    r1 = fit_rung1(panel, unit, l1_phi=L1, l1_c=L1, n_bags=1, block_len=8,
                   rng=np.random.default_rng(1))
    with pytest.raises(ValueError, match="weights"):
        fit_temperature(panel, other, r1, l1_T=L1, n_bags=1, block_len=8,
                        rng=np.random.default_rng(2))


# --- rung 2 -------------------------------------------------------------------------------------

def rung2(seed, n_bags=20, **kw):
    panel, std, stds, truth = world(seed, **kw)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES + ("credit_growth_3y",),
                       first_valid={"credit_growth_3y": "1956Q1"})
    fit = fit_rung2(panel, cs, n_folds=5, min_gain=MIN_GAIN, n_bags=n_bags, block_len=8,
                    rng=np.random.default_rng(seed + 200))
    return fit, truth


def test_rung2_recovers_planted_circulation_on_the_strain_sample():
    # W shows in node balances only as constant inflows, told apart from alpha by the time
    # variation of c: here c is proportional to 1/spread (no constant part). At SNR 1 this W
    # is found in only part of the seeds (rates in the task report), so this checks the
    # estimator at SNR 4.
    fit, truth = rung2(4, n_bags=2, curl=0.5, baseline_share=0.0, snr=4.0)
    circ = fit.variants["circulation"]
    planted = truth["curl"].sum(axis=1)
    got = np.asarray(circ.circulation_inflow)
    print("rung 2 held-out gains:", {k: round(v.heldout_gain, 4) for k, v in fit.variants.items()})
    print("planted inflow:", np.round(planted, 5), "recovered:", np.round(got, 5))
    assert fit.sample[0] == "1956Q1"
    assert fit.circulation_selected
    assert np.corrcoef(planted, got)[0, 1] > 0.9
    assert abs(sum(got)) < 1e-12
    w = np.asarray(circ.circulation)
    assert np.allclose(w, -w.T)
    assert np.allclose(w.sum(axis=1), got)


@pytest.mark.slow
def test_rung2_false_selection_rates():
    """No W and no memory planted, in the worlds of the positive tests: the circulation world
    (c proportional to 1/spread, SNR 4) and the memory world (default). Seeds 20-27, all of
    them. Bound: the held-out rule at MIN_GAIN may select a null component in at most 2 of 8
    worlds; observed when this test was written: circulation 1/8 (seed 20, gain 0.0105) in
    the circulation world, 0/8 in the default world; memory 0/8 in both; bagged strain
    inclusion 0.0 in every world. MIN_GAIN itself is left to Stage 0."""
    seeds = range(20, 28)
    for label, kw in (("circulation world", dict(baseline_share=0.0, snr=4.0)),
                      ("memory world", {})):
        fits = [rung2(seed, **kw)[0] for seed in seeds]
        circ = sum(f.circulation_selected for f in fits)
        mem = sum(f.memory_selected for f in fits)
        inclusion = [f.contenders["credit_growth_3y"].inclusion for f in fits]
        print(f"{label}: circulation {circ}/8, memory {mem}/8, strain inclusion {inclusion}, "
              f"circulation gains {[round(f.variants['circulation'].heldout_gain, 4) for f in fits]}")
        assert circ <= 2 and mem <= 2
        assert np.mean(inclusion) < 0.2


def test_rung2_pure_cycle_circulation_is_invisible_in_node_balances():
    fit, _ = rung2(6, n_bags=2, curl=0.5, cycle=True)
    assert not fit.circulation_selected


@pytest.mark.slow
def test_rung2_recovers_planted_strain_memory():
    fit, _ = rung2(7, mem=0.5, mem_tau=1.0)
    mem = fit.variants["memory"]
    print("memory:", mem.mem_gain, mem.mem_tau, mem.heldout_gain)
    strain = fit.contenders["credit_growth_3y"]
    assert fit.memory_selected
    assert mem.mem_gain > 0
    assert strain.slot == "strain"
    assert strain.inclusion >= 0.9
    assert len(strain.bag_coefficients) == len(strain.bag_effects) == 20
    assert len(strain.era_coefficients) == len(strain.era_t) == len(strain.era_effects) == 3


# --- rung 3 -------------------------------------------------------------------------------------

def test_inertia_filter_is_the_exact_quarterly_integral_of_the_simulator():
    rng = np.random.default_rng(0)
    t, n = 30, 4
    upper = np.triu(rng.uniform(0.01, 0.05, size=(t, n, n)), 1)
    c = upper + upper.transpose(0, 2, 1)
    args = dict(rho0=rng.normal(size=n), source=rng.normal(scale=0.01, size=(t, n)),
                dilution=np.full(t, 0.015), conductance=c, alpha=rng.normal(size=n),
                kappa=0.4, x_phi=rng.normal(size=(t, n, 1)), beta=np.array([0.7]))
    for tau in (0.0, 0.4, 1.5, 6.0):
        rho, inflow, _ = fluidnet.simulate_batch(**args, tau=tau)
        rho_prev = np.vstack([args["rho0"], rho[0, :-1]])
        phi = args["alpha"] + 0.4 * rho_prev + 0.7 * args["x_phi"][:, :, 0]
        darcy = np.einsum("tij,tj->ti", c, phi) - c.sum(axis=2) * phi
        assert np.max(np.abs(darcy_inertia_filter(darcy, tau) - inflow[0])) < 1e-13


def test_rung3_recovers_planted_inertia_and_keeps_the_inertia_reading():
    panel, std, stds, _ = world(8, tau=1.5)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES)
    fit = fit_rung3(panel, cs, alpha=0.05)
    print("rung 3 (tau 1.5):", dataclasses.asdict(fit))
    assert 1.0 < fit.tau < 2.2
    assert fit.common_factor_p < 0.05
    assert fit.inertia_reading_p > 0.05
    assert fit.inertia_identified


def test_rung3_rejects_the_inertia_reading_of_ar1_errors():
    panel, std, stds, _ = world(9, ar1_error=0.5)
    cs = contender_set(std, stds, PHI_NAMES + C_NAMES)
    fit = fit_rung3(panel, cs, alpha=0.05)
    print("rung 3 (AR(1) errors):", dataclasses.asdict(fit))
    assert fit.inertia_reading_p < 0.05
    assert fit.common_factor_p > 0.05
    assert not fit.inertia_identified


# --- rung 4 -------------------------------------------------------------------------------------

@pytest.mark.slow
@pytest.mark.parametrize(("drag", "drag_args", "verdict"), [
    ("linear", None, "linear"),
    ("forchheimer", {"drag_beta": 400.0}, "forchheimer"),
    ("carreau", {"carreau_ratio": 4.0, "carreau_scale": 0.003, "carreau_index": 0.3}, "carreau"),
])
def test_rung4_splits_forchheimer_from_carreau(drag, drag_args, verdict):
    panel, std, stds, _ = world(10, drag=drag, drag_args=drag_args, snr=2.0)
    cs = contender_set(std, stds, ("gross_saving_gdp", "leverage_ratio", "inv_spread"))
    fit = fit_rung4(panel, cs, alpha=0.05)
    print(f"rung 4 ({drag}):", dataclasses.asdict(fit))
    assert "inv_spread" in fit.c_names
    assert fit.verdict == verdict


# --- one variable, one role ---------------------------------------------------------------------

def evidence(name, slot, inclusion, bag_effects, era_effects, coefficient=1.0):
    bags = [e if e > 0 else 0.0 for e in bag_effects]
    return ContenderEvidence(
        name=name, slot=slot, coefficient=coefficient, effect=float(np.mean(bags)),
        inclusion=inclusion, bag_coefficients=bags, bag_effects=bags,
        era_coefficients=[1.0] * len(era_effects), era_t=[3.0] * len(era_effects),
        era_effects=era_effects)


def fake_fit(*evs):
    return RungFit(rung=1, sample=[QUARTERS[0], QUARTERS[-1]], n_quarters=246, eras=[],
                   penalties={}, n_bags=len(evs[0].bag_effects), block_len=8, alpha=[0.0] * N,
                   baseline=1.0, kappa=None, r2=0.5, flux_scale=1.0, weights=OFF.tolist(),
                   contenders={e.name: e for e in evs})


def test_identify_roles_flags_a_variable_with_an_unstable_winner_across_slots():
    fits = [fake_fit(evidence("x_phi", "phi", 1.0, [0.3, 0.1, 0.3, 0.1], [0.2, 0.1, 0.2]),
                     evidence("x_c", "c", 1.0, [0.1, 0.3, 0.1, 0.3], [0.1, 0.2, 0.1]),
                     evidence("g", "phi", 0.95, [0.2] * 4, [0.2] * 3),
                     evidence("n", "c", 0.2, [0.0, 0.0, 0.0, 0.1], [0.0] * 3))]
    roles = identify_roles(fits, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert roles["variables"]["x"]["verdict"] == "not identified"
    assert roles["contenders"]["x_phi"]["verdict"] == "not identified"
    assert roles["contenders"]["x_c"]["verdict"] == "not identified"
    assert roles["contenders"]["g"]["verdict"] == "identified"
    assert roles["contenders"]["n"]["verdict"] == "empty"
    assert roles["slots"]["phi"]["identified"] == ["g"]
    assert roles["slots"]["c"]["verdict"] == "not identified"
    assert roles["contenders"]["g"]["inclusion"] == 0.95
    json.dumps(roles, allow_nan=False)


def test_identify_roles_keeps_a_consistent_winner_and_excludes_the_other_slot():
    fits = [fake_fit(evidence("x_phi", "phi", 1.0, [0.3, 0.3, 0.3, 0.3], [0.2, 0.3, 0.2]),
                     evidence("x_c", "c", 0.9, [0.1, 0.1, 0.0, 0.1], [0.1, 0.1, 0.1]))]
    roles = identify_roles(fits, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert roles["variables"]["x"] == {**roles["variables"]["x"], "verdict": "identified",
                                       "role": "phi"}
    assert roles["contenders"]["x_phi"]["verdict"] == "identified"
    assert roles["contenders"]["x_c"]["verdict"] == "excluded"
    assert roles["slots"]["c"]["verdict"] == "empty"


def test_identify_roles_takes_separate_inclusion_and_winner_share_thresholds():
    # phi wins 3 of 4 bags (share 0.75) and every era; both contenders pass inclusion 0.8
    fits = [fake_fit(evidence("x_phi", "phi", 1.0, [0.3, 0.3, 0.3, 0.1], [0.2, 0.2, 0.2]),
                     evidence("x_c", "c", 0.9, [0.1, 0.1, 0.1, 0.3], [0.1, 0.1, 0.1]))]
    lenient = identify_roles(fits, 0.8, winner_share=0.7, variables={"x_phi": "x", "x_c": "x"})
    strict = identify_roles(fits, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert lenient["variables"]["x"]["winner_share"] == 0.75
    assert lenient["variables"]["x"]["verdict"] == "identified"
    assert strict["variables"]["x"]["verdict"] == "not identified"
    assert identify_roles(fits, 0.95, winner_share=0.7,
                          variables={"x_phi": "x", "x_c": "x"})["contenders"]["x_c"][
        "verdict"] == "empty"


def test_identify_roles_flags_a_winner_that_changes_across_eras():
    fits = [fake_fit(evidence("x_phi", "phi", 1.0, [0.3] * 4, [0.2, 0.05, 0.2]),
                     evidence("x_c", "c", 1.0, [0.1] * 4, [0.1, 0.2, 0.1]))]
    roles = identify_roles(fits, 0.8, winner_share=0.8, variables={"x_phi": "x", "x_c": "x"})
    assert roles["variables"]["x"]["verdict"] == "not identified"


def two_slot_roles(seed, x_in_phi, x_in_c):
    panel, std, stds, truth = world(seed, x_in_phi=x_in_phi, x_in_c=x_in_c)
    std = {**std, "x_phi": truth["x_std"], "x_c": truth["x_edge"]}
    slots = {**SLOTS, "x_phi": "phi", "x_c": "c"}
    cs = make_contenders({k: std[k] for k in PHI_NAMES + C_NAMES + ("x_phi", "x_c")}, slots, stds)
    fit = fit_rung1(panel, cs, l1_phi=L1, l1_c=L1, n_bags=50, block_len=8,
                    rng=np.random.default_rng(seed))
    roles = identify_roles([fit], 0.8, winner_share=0.8,
                           variables={"x_phi": "x", "x_c": "x"})
    return roles["variables"]["x"], fit.contenders


@pytest.mark.slow
def test_identify_roles_on_a_variable_planted_in_two_slots():
    # In a balanced world the verdict is a property of the bags, not of the world, so it is not
    # pinned to one seed. What must hold: a verdict over two included slots follows the
    # stability rule, and a clearly dominant planted slot is never lost to the weaker one.
    seeds = (11, 12, 13, 14)
    both = unresolved = 0
    for seed in seeds:
        var, _ = two_slot_roles(seed, 0.5, 1.0)
        print("balanced", seed, var["slots_included"], var["verdict"], var["role"],
              var["winner_share"], var["era_winners"])
        assert var["slots_included"] in (["c"], ["phi"], ["c", "phi"])
        if var["slots_included"] == ["c", "phi"]:
            both += 1
            stable = (var["winner_share"] >= 0.8
                      and len(set(var["era_winners"])) == 1)
            assert (var["verdict"] == "identified") == stable
            unresolved += var["verdict"] == "not identified"
        else:
            assert var["verdict"] == "identified" and var["slots_included"] == [var["role"]]
    print(f"balanced world: both slots included in {both}/{len(seeds)} seeds, "
          f"not identified in {unresolved}/{both}")
    assert both >= 1
    for (x_in_phi, x_in_c), weaker in (((1.0, 0.25), "c"), ((0.1, 1.0), "phi")):
        for seed in seeds:
            var, _ = two_slot_roles(seed, x_in_phi, x_in_c)
            print("dominant", x_in_phi, x_in_c, seed, var["verdict"], var["role"])
            assert var["role"] != weaker

