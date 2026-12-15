"""Stage 3 for the real fit (design §6): the four tests' statistics and units of work, the
Dirichlet-energy null, the spectral check and the verdict rule. Pre-registration: `fit_design`.

Units of work are plain functions of a context (`GateContext`) and a small task tuple, so the
run can spread them over a process pool (`run_fit`). Every statistic is computed on the panel
trimmed to the common valid span of the contenders its surrogates randomise (`same_sample`),
on the data and on every surrogate alike.
"""

from dataclasses import dataclass, replace

import numpy as np

from econostockes.discovery import fit_design as fd
from econostockes.discovery.contenders import ContenderSet
from econostockes.discovery.fit import (
    fit_rung1,
    fit_rung2,
    fit_rung3,
    fit_rung4,
    fit_temperature,
)
from econostockes.discovery.fit_core import (
    assemble,
    block_bootstrap,
    flux_shares,
    select_rows,
    solve_bilinear,
)
from econostockes.discovery.fit_models import N, P_PERP, slice_contenders, slice_panel
from econostockes.discovery.fit_rungs import _fit_variant, _predict
from econostockes.discovery.forecast import (
    crps_ensemble,
    density_paths,
    forecast_origin,
    panel_until,
)
from econostockes.discovery.nulls import (
    iaaft_surrogates,
    null_test,
    phase_surrogates,
    sector_shuffle_surrogates,
)
from econostockes.discovery.panel import DiscoveryPanel, quarter_index


@dataclass(frozen=True, eq=False)
class GateContext:
    """What every unit needs: data, frozen settings and the Stage 1+2 results it conditions on."""

    panel: DiscoveryPanel
    contenders: ContenderSet
    cfg: dict                 # thresholds of the frozen config
    support_phi: tuple
    support_c: tuple
    rung1_fit: object         # the real full-sample RungFit (temperature statistics need it)
    n_bags: int
    n_surrogates: int
    forecast: dict | None = None   # origins, n_paths, specs, settings for test 3


# --- samples ------------------------------------------------------------------------------------

def same_sample(contenders: ContenderSet, names) -> str:
    """The first quarter on which every named contender exists (the surrogate block's span)."""
    return contenders.common_valid_range(list(names))[0]


def trim(panel: DiscoveryPanel, contenders: ContenderSet, first: str):
    """The panel and contenders from quarter `first` on."""
    i = panel.quarters.index(first)
    return slice_panel(panel, i), slice_contenders(contenders, i)


def resample(panel: DiscoveryPanel, contenders: ContenderSet, idx: np.ndarray):
    """A bag: the rows idx of J and of every contender, under the original quarter labels (so
    the sample start and the era cuts stay where they were). Joins count as consecutive."""
    J = np.asarray(panel.J, dtype=float)[idx]
    return (replace(panel, J=J),
            replace(contenders, standardized={k: v[idx] for k, v in contenders.standardized.items()},
                    raw={k: v[idx] for k, v in contenders.raw.items()}))


def era_slice(panel, contenders, era):
    i0, i1 = panel.quarters.index(era[0]), panel.quarters.index(era[1])
    return slice_panel(panel, i0, i1 + 1), slice_contenders(contenders, i0, i1 + 1)


# --- statistics (test 2): identical on the data and on every surrogate --------------------------

RUNG1_NAMES = fd.PHI_NAMES + fd.C_NAMES


def stat_rung1(panel, contenders, ctx: GateContext) -> dict:
    """Flux share of each rung-1 contender and the R^2 of the penalised full-sample fit."""
    d = assemble(panel, contenders, list(fd.PHI_NAMES), list(fd.C_NAMES))
    rows = np.arange(len(d.quarters))
    sol = solve_bilinear(d, rows, ctx.cfg["l1_phi"], ctx.cfg["l1_c"])
    y, G, _, _ = select_rows(d, rows)
    fitted = np.tensordot(sol.theta, G, axes=1) @ sol.w
    r2 = float(1 - np.sum((y - fitted) ** 2) / np.sum((y - y.mean()) ** 2))
    shares = flux_shares(d, rows, sol)
    return {"sample": [d.quarters[0], d.quarters[-1]], "r2": r2,
            "effect": {k: float(s) for k, s in zip(d.phi_names + d.c_names, shares)}}


def stat_heat(panel, contenders, ctx: GateContext) -> dict:
    """Variance share of each temperature contender, on the real rung-1 fit."""
    fit = fit_temperature(panel, contenders, ctx.rung1_fit, l1_T=ctx.cfg["l1_T"], n_bags=1,
                          block_len=ctx.cfg["block_len"], rng=np.random.default_rng(0),
                          t_names=list(fd.T_NAMES))
    return {"sample": fit.sample, "effect": {k: e.effect for k, e in fit.contenders.items()}}


def stat_rung2(panel, contenders, ctx: GateContext) -> dict:
    fit = fit_rung2(panel, contenders, n_folds=ctx.cfg["rung2_folds"],
                    min_gain=ctx.cfg["min_gain"], n_bags=1, block_len=ctx.cfg["block_len"],
                    rng=np.random.default_rng(0), phi_names=list(ctx.support_phi),
                    c_names=list(ctx.support_c), mem_taus=tuple(ctx.cfg["mem_taus"]))
    return {"sample": fit.sample, "circulation": fit.variants["circulation"].heldout_gain,
            "memory": fit.variants["memory"].heldout_gain}


def stat_rung3(panel, contenders, ctx: GateContext) -> dict:
    fit = fit_rung3(panel, contenders, alpha=ctx.cfg["rung3_alpha"],
                    phi_names=list(ctx.support_phi), c_names=list(ctx.support_c),
                    tau_max=ctx.cfg["tau_max"])
    return {"sample": [fit.sample[0], fit.sample[1]], "inertia": fit.common_factor_lr}


def stat_rung4(panel, contenders, ctx: GateContext) -> dict:
    fit = fit_rung4(panel, contenders, alpha=ctx.cfg["rung4_alpha"],
                    phi_names=list(ctx.support_phi), c_names=list(ctx.support_c))
    return {"sample": fit.sample, "forchheimer": fit.forchheimer_lr, "carreau": fit.carreau_lr}


STATISTICS = {"rung1": stat_rung1, "heat": stat_heat, "rung2": stat_rung2, "rung3": stat_rung3,
              "rung4": stat_rung4}


def block_names(rung: str, ctx: GateContext) -> list[str]:
    """The contenders a rung's surrogates randomise (only those its statistic uses)."""
    support = list(ctx.support_phi) + list(ctx.support_c)
    if rung == "rung1":
        return list(RUNG1_NAMES)
    if rung == "heat":
        return list(fd.T_NAMES)
    if rung == "rung2":
        return support + [fd.STRAIN_NAME]
    if rung == "rung3":
        return support
    if rung == "rung4":
        return support + ([] if fd.SPREAD_NAME in support else [fd.SPREAD_NAME])
    raise ValueError(rung)


def data_statistic(rung: str, ctx: GateContext) -> dict | None:
    names = block_names(rung, ctx)
    if not names:
        return None
    panel, cs = trim(ctx.panel, ctx.contenders, same_sample(ctx.contenders, names))
    return STATISTICS[rung](panel, cs, ctx)


def surrogate_unit(ctx: GateContext, task) -> dict:
    """task = (rung, family, i): one surrogate of the family, its statistic on the same sample."""
    rung, family, i = task
    names = block_names(rung, ctx)
    rng = np.random.default_rng([fd.SEEDS[f"{family}_{rung}"], i])
    detrend = ctx.cfg["detrend"]
    if family == "phase":
        sur = phase_surrogates(ctx.panel, ctx.contenders, n_surrogates=1, rng=rng,
                               detrend=detrend, names=names)[0]
    elif family == "shuffle":
        sur = sector_shuffle_surrogates(ctx.panel, ctx.contenders, n_surrogates=1, rng=rng,
                                        names=names)[0]
    elif family == "iaaft":
        sur = iaaft_surrogates(ctx.panel, ctx.contenders, n_surrogates=1, rng=rng,
                               detrend=detrend, names=names,
                               max_iter=ctx.cfg["iaaft_max_iter"])[0]
    else:
        raise ValueError(family)
    first = same_sample(ctx.contenders, names)
    if same_sample(sur.contenders, names) != first:
        raise RuntimeError(f"{rung} {family} surrogate {i} starts at "
                           f"{same_sample(sur.contenders, names)}, the data at {first}")
    panel, cs = trim(sur.panel, sur.contenders, first)
    return {"rung": rung, "family": family, "i": i, **STATISTICS[rung](panel, cs, ctx)}


def check_same_samples(data: dict, surrogates: list[dict]) -> None:
    """Refuse a comparison in which a surrogate statistic is on another sample than the data's."""
    for s in surrogates:
        if list(s["sample"]) != list(data["sample"]):
            raise RuntimeError(f"{s['rung']} {s['family']} surrogate {s['i']} was fitted on "
                               f"{s['sample']}, the data on {data['sample']}")


def surrogate_test(observed: float, null: list[float], quantile: float) -> dict:
    t = null_test(observed, null, quantile=quantile)
    return {"observed": t.observed, "threshold": t.threshold, "p_value": t.p_value, "n": t.n,
            "beats": t.beats}


# --- bags (test 1 for the rung terms) -----------------------------------------------------------

def circulation_bag(ctx: GateContext, b: int) -> dict:
    """Circulation variant against rung 1, fitted on a bag, compared on the quarters left out."""
    rng = np.random.default_rng([fd.SEEDS["circulation_bags"], b])
    d = assemble(ctx.panel, ctx.contenders, list(ctx.support_phi), list(ctx.support_c),
                 start_names=[fd.STRAIN_NAME])
    t = len(d.quarters)
    idx = block_bootstrap(t, ctx.cfg["block_len"], rng)
    out = np.setdiff1d(np.arange(t), idx)
    if not len(out):
        return {"b": b, "gain": None, "selected": False}
    F_circ = np.broadcast_to(np.vstack([np.eye(N - 1), -np.ones(N - 1)]), (t, N, N - 1))
    mem_taus = tuple(ctx.cfg["mem_taus"])
    base, F0, _ = _fit_variant(d, idx, None, None, mem_taus)
    circ, F1, _ = _fit_variant(d, idx, F_circ, None, mem_taus)
    y, f0 = _predict(d, out, base, F0)
    _, f1 = _predict(d, out, circ, F1)
    gain = float(1 - np.sum((y - f1) ** 2) / np.sum((y - f0) ** 2))
    return {"b": b, "gain": gain, "selected": gain > ctx.cfg["min_gain"]}


def _bag_panel(ctx: GateContext, seed: int, b: int, names):
    first = same_sample(ctx.contenders, names) if names else ctx.panel.quarters[0]
    panel, cs = trim(ctx.panel, ctx.contenders, first)
    rng = np.random.default_rng([seed, b])
    return resample(panel, cs, block_bootstrap(len(panel.quarters), ctx.cfg["block_len"], rng))


def rung3_bag(ctx: GateContext, b: int) -> dict:
    panel, cs = _bag_panel(ctx, fd.SEEDS["rung3_bags"], b, block_names("rung3", ctx))
    fit = fit_rung3(panel, cs, alpha=ctx.cfg["rung3_alpha"], phi_names=list(ctx.support_phi),
                    c_names=list(ctx.support_c), tau_max=ctx.cfg["tau_max"])
    return {"b": b, "selected": bool(fit.inertia_identified), "tau": fit.tau,
            "tau_encompassing": fit.tau_encompassing}


def rung4_bag(ctx: GateContext, b: int) -> dict:
    panel, cs = _bag_panel(ctx, fd.SEEDS["rung4_bags"], b, block_names("rung4", ctx))
    fit = fit_rung4(panel, cs, alpha=ctx.cfg["rung4_alpha"], phi_names=list(ctx.support_phi),
                    c_names=list(ctx.support_c))
    return {"b": b, "verdict": fit.verdict}


# --- per-era fits -------------------------------------------------------------------------------

def era_unit(ctx: GateContext, task) -> dict:
    """task = (rung, e): the rung refitted on era e alone with the frozen settings."""
    rung, e = task
    era = ctx.cfg["eras"][e]
    panel, cs = era_slice(ctx.panel, ctx.contenders, era)
    rng = np.random.default_rng([fd.SEEDS["eras"], e, ["rung1", "rung2", "rung3", "rung4",
                                                         "circulation_t"].index(rung)])
    bags, b = ctx.n_bags, ctx.cfg["block_len"]
    sup_phi, sup_c = list(ctx.support_phi), list(ctx.support_c)
    out = {"rung": rung, "era": list(era)}
    if rung == "rung1":
        fit = fit_rung1(panel, cs, l1_phi=ctx.cfg["l1_phi"], l1_c=ctx.cfg["l1_c"], n_bags=bags,
                        block_len=b, rng=rng, phi_names=list(fd.PHI_NAMES),
                        c_names=list(fd.C_NAMES))
        out.update(sample=fit.sample, r2=fit.r2, kappa=fit.kappa,
                   inclusion={k: v.inclusion for k, v in fit.contenders.items()},
                   coefficient={k: v.coefficient for k, v in fit.contenders.items()})
    elif rung == "rung2":
        fit = fit_rung2(panel, cs, n_folds=ctx.cfg["rung2_folds"], min_gain=ctx.cfg["min_gain"],
                        n_bags=bags, block_len=b, rng=rng, phi_names=sup_phi, c_names=sup_c,
                        mem_taus=tuple(ctx.cfg["mem_taus"]))
        out.update(sample=fit.sample, circulation_gain=fit.variants["circulation"].heldout_gain,
                   memory_gain=fit.variants["memory"].heldout_gain,
                   circulation_selected=fit.circulation_selected,
                   memory_selected=fit.memory_selected,
                   circulation_inflow=fit.variants["circulation"].circulation_inflow,
                   mem_gain=fit.variants["memory"].mem_gain,
                   mem_tau=fit.variants["memory"].mem_tau,
                   strain_inclusion=fit.contenders[fd.STRAIN_NAME].inclusion)
    elif rung == "rung3":
        fit = fit_rung3(panel, cs, alpha=ctx.cfg["rung3_alpha"], phi_names=sup_phi,
                        c_names=sup_c, tau_max=ctx.cfg["tau_max"])
        out.update(sample=fit.sample, tau=fit.tau, tau_encompassing=fit.tau_encompassing,
                   rho_encompassing=fit.rho_encompassing,
                   common_factor_p=fit.common_factor_p, inertia_reading_p=fit.inertia_reading_p,
                   inertia_identified=fit.inertia_identified)
    elif rung == "rung4":
        fit = fit_rung4(panel, cs, alpha=ctx.cfg["rung4_alpha"], phi_names=sup_phi,
                        c_names=sup_c)
        out.update(sample=fit.sample, verdict=fit.verdict, forchheimer_beta=fit.forchheimer_beta,
                   forchheimer_p=fit.forchheimer_p, carreau_ratio=fit.carreau_ratio,
                   carreau_p=fit.carreau_p)
    elif rung == "circulation_t":
        out.update(circulation_era_draws(ctx, panel, cs, rng))
    else:
        raise ValueError(rung)
    return out


def circulation_era_draws(ctx: GateContext, panel, cs, rng) -> dict:
    """The era's circulation inflow vector and n_bags block-bootstrap refits of it (fit_rung2's
    circulation variant on the strain sample, as the era fits of fit_rung2)."""
    d = assemble(panel, cs, list(ctx.support_phi), list(ctx.support_c),
                 start_names=[fd.STRAIN_NAME])
    t = len(d.quarters)
    F_circ = np.broadcast_to(np.vstack([np.eye(N - 1), -np.ones(N - 1)]), (t, N, N - 1))
    basis = np.vstack([np.eye(N - 1), -np.ones(N - 1)])
    mem_taus = tuple(ctx.cfg["mem_taus"])

    def inflow(rows):
        sol, _, _ = _fit_variant(d, rows, F_circ, None, mem_taus)
        return basis @ sol.v[:N - 1] * d.scale

    full = inflow(np.arange(t))
    draws = [inflow(block_bootstrap(t, ctx.cfg["block_len"], rng)) for _ in range(ctx.n_bags)]
    return {"sample": [d.quarters[0], d.quarters[-1]], "inflow": full.tolist(),
            "draws": [x.tolist() for x in draws]}


# --- test 3: one forecast origin ----------------------------------------------------------------

def origin_unit(ctx: GateContext, origin: str) -> dict:
    """Losses of every model at one origin: J, rho and the 1-perp projection of J, per horizon."""
    fc = ctx.forecast
    H = max(fc["horizons"])
    exog, paths = forecast_origin(ctx.panel, origin, fc["forecasters"], horizon=H,
                                  exog_p=fc["exog_p"], n_paths=fc["n_paths"], seed=fc["seed"],
                                  exog_model=fc["exog_model"])
    info = panel_until(ctx.panel, origin)
    t0 = ctx.panel.quarters.index(origin)
    J = np.asarray(ctx.panel.J[:, :N], dtype=float)
    out = {}
    for name, p in paths.items():
        rho = density_paths(info, exog, p)
        sims = {"J": p, "rho": rho, "J_perp": p @ P_PERP}
        actual = {"J": J, "rho": np.asarray(ctx.panel.rho, dtype=float), "J_perp": J @ P_PERP}
        out[name] = {tg: {str(h): {"se": float(np.mean((sims[tg][:, h - 1].mean(axis=0)
                                                         - actual[tg][t0 + h]) ** 2)),
                                   "crps": float(np.mean(crps_ensemble(sims[tg][:, h - 1],
                                                                       actual[tg][t0 + h])))}
                           for h in fc["horizons"]} for tg in sims}
    return {"origin": origin, "losses": out}


# --- test 4: era signs --------------------------------------------------------------------------

def era_sign_gate(coefficients, t_values, threshold: float, *, signed: bool) -> dict:
    """The era gate (fit_design test 4) on three era coefficients (1953-73, 1974-94, 1995-2014).

    signed: same non-zero sign in eras 2 and 3 and no era-1 coefficient of the opposite sign
    with |t| > threshold (no t with a non-zero opposite coefficient counts as significant);
    strict: same non-zero sign in all three. Sign-constrained (signed=False): present (> 0) in
    eras 2 and 3; strict: in all three.
    """
    c = [None if v is None else float(v) for v in coefficients]
    if len(c) != 3 or any(v is None for v in c):
        return {"gate": None, "strict": None, "coefficients": c, "t": list(t_values),
                "reason": "not three era coefficients"}
    s = [int(np.sign(v)) for v in c]
    if not signed:
        return {"gate": bool(c[1] > 0 and c[2] > 0), "strict": bool(all(v > 0 for v in c)),
                "coefficients": c, "signs": s, "t": list(t_values), "reading": "sign-constrained"}
    ref = s[1]
    gate = ref != 0 and s[2] == ref
    t1 = t_values[0] if t_values else None
    opposite = s[0] == -ref and ref != 0
    significant = opposite and (t1 is None or abs(t1) > threshold)
    return {"gate": bool(gate and not significant), "strict": bool(ref != 0 and s[0] == ref
                                                                   and s[2] == ref),
            "coefficients": c, "signs": s, "t": list(t_values), "reading": "signed",
            "era1_opposite_significant": bool(significant)}


def t_like(value: float, draws) -> float | None:
    draws = np.asarray(draws, dtype=float)
    sd = float(np.std(draws, ddof=1)) if len(draws) > 1 else 0.0
    return float(value / sd) if sd > 0 else None


# --- the Dirichlet-energy null ------------------------------------------------------------------

def dirichlet_energy(phi: np.ndarray, cond: np.ndarray) -> float:
    """Mean over quarters of phi_t' L_t phi_t / ||phi_t||^2, phi_t centred, L_t = D_t - C_t."""
    phi = phi - phi.mean(axis=1, keepdims=True)
    L = np.einsum("tij->ti", cond)[:, :, None] * np.eye(cond.shape[1]) - cond
    num = np.einsum("ti,tij,tj->t", phi, L, phi)
    den = np.einsum("ti,ti->t", phi, phi)
    ok = den > 0
    return float(np.mean(num[ok] / den[ok]))


def _eigen_rotation(Lbar: np.ndarray, rng, tol: float = 1e-9) -> np.ndarray:
    """A random orthogonal map acting within each eigenspace of Lbar (keeps the 1 direction)."""
    vals, vecs = np.linalg.eigh(Lbar)
    R = np.zeros_like(Lbar)
    i = 0
    while i < len(vals):
        j = i + 1
        while j < len(vals) and abs(vals[j] - vals[i]) <= tol * max(1.0, abs(vals[i])):
            j += 1
        V = vecs[:, i:j]
        if j - i == 1:
            Q = np.array([[rng.choice([-1.0, 1.0])]])
        else:
            Q, r = np.linalg.qr(rng.standard_normal((j - i, j - i)))
            Q = Q * np.sign(np.diag(r))
        R += V @ Q @ V.T
        i = j
    return R


def dirichlet_null(phi: np.ndarray, cond: np.ndarray, *, n_null: int, quantile: float,
                   rng) -> dict:
    """Observed energy against sector permutations of phi and eigenspace-matched potentials."""
    obs = dirichlet_energy(phi, cond)
    n = phi.shape[1]
    perm, eig = [], []
    Lbar = (np.einsum("tij->ti", cond)[:, :, None] * np.eye(n) - cond).mean(axis=0)
    for _ in range(n_null):
        p = rng.permutation(n)
        while (p == np.arange(n)).all():
            p = rng.permutation(n)
        perm.append(dirichlet_energy(phi[:, p], cond))
        eig.append(dirichlet_energy(phi @ _eigen_rotation(Lbar, rng).T, cond))
    out = {"observed": obs}
    for name, null in (("sector_permutation", perm), ("eigen_matched", eig)):
        null = np.asarray(null)
        spread = float(np.std(null))
        degenerate = spread <= 1e-9 * max(1.0, abs(obs))
        lo = float((1 + (null <= obs).sum()) / (len(null) + 1))
        hi = float((1 + (null >= obs).sum()) / (len(null) + 1))
        out[name] = {"null_mean": float(null.mean()), "null_sd": spread,
                     "q_low": float(np.quantile(null, 1 - quantile)),
                     "q_high": float(np.quantile(null, quantile)),
                     "p_two_sided": None if degenerate else float(min(1.0, 2 * min(lo, hi))),
                     "degenerate": bool(degenerate)}
    out["degenerate"] = bool(out["sector_permutation"]["degenerate"]
                             and out["eigen_matched"]["degenerate"])
    if out["degenerate"]:
        out["note"] = ("every 1-perp potential has the same normalised Dirichlet energy under the "
                       "fitted conductance (edge-uniform on K8), so the null carries no evidence")
    return out


# --- verdicts -----------------------------------------------------------------------------------

def power_text(power: dict) -> str:
    if power.get("power") is None:
        return "Stage 0 power not measured"
    return f"Stage 0 power {power['power']:.3g} at {power['setting']}"


def term_verdict(tests: dict, power: dict, *, era_key: str = "gate") -> str:
    """fit_design's verdict rule over tests {"test1".."test4": {"passed": bool | None, ...}}.

    test 4 is read with `era_key` ("gate", or "strict" for the sensitivity verdict).
    """
    passed = {k: tests[k].get("passed") for k in ("test1", "test2", "test3")}
    passed["test4"] = tests["test4"].get(era_key)
    if all(v is True for v in passed.values()):
        return "present"
    if tests["test1"].get("role") == "not identified":
        return "not identified"
    failed = [k for k, v in passed.items() if v is False]
    unrun = [k for k, v in passed.items() if v is None]
    p = power.get("power")
    if failed:
        if p is not None and p >= fd.POWER_TARGET:
            return f"absent (tested: {power_text(power)})"
        why = "Stage 0 power not measured" if p is None else \
            f"Stage 0 power {p:.3g} < {fd.POWER_TARGET} at {power['setting']}"
        return f"not testable ({why})"
    reasons = "; ".join(f"{k}: {tests[k].get('reason', 'not run')}" for k in unrun)
    return f"not testable ({reasons})"


def inclusion_test(inclusion: float | None, threshold: float, role: str | None) -> dict:
    """Test 1: inclusion >= threshold and the one-role rule did not fail or exclude the term."""
    if inclusion is None:
        return {"passed": None, "inclusion": None, "threshold": threshold, "role": role,
                "reason": "no bagged inclusion"}
    ok = inclusion >= threshold and role not in ("not identified", "excluded")
    return {"passed": bool(ok), "inclusion": float(inclusion), "threshold": float(threshold),
            "role": role}


def forecast_test(scores: dict, model: str, baselines: dict | None = None) -> dict:
    """Test 3: J CRPS and J RMSE below every baseline's at every horizon (the strict rule).

    baselines: label -> forecast model name (default: the frozen CV-best VARX and the random
    walk). Margins (baseline minus model) and Diebold-Mariano p-values are reported beside.
    """
    baselines = baselines or {b: b for b in fd.BASELINES}
    if model not in scores["crps"]["J"]:
        return {"passed": None, "model": model, "reason": "model not forecast"}
    out = {"model": model, "baselines": dict(baselines), "against": {}}
    crps, rmse = scores["crps"]["J"], scores["rmse"]["J"]
    for label, base in baselines.items():
        per_h = {}
        for h in scores["horizons"]:
            h = str(h)
            dm = scores["dm"].get(model, {}).get(base, {}).get(h, {})
            per_h[h] = {
                "crps": crps[model][h], "crps_base": crps[base][h],
                "rmse": rmse[model][h], "rmse_base": rmse[base][h],
                "crps_margin": crps[base][h] - crps[model][h],
                "rmse_margin": rmse[base][h] - rmse[model][h],
                "crps_skill": 1 - crps[model][h] / crps[base][h],
                "rmse_skill": 1 - rmse[model][h] / rmse[base][h],
                "dm_crps": dm.get("crps"), "dm_se": dm.get("se")}
        lower = all(v["crps"] < v["crps_base"] and v["rmse"] < v["rmse_base"]
                    for v in per_h.values())
        out["against"][label] = {"model": base, "passed": bool(lower), "by_h": per_h}
    out["passed"] = all(v["passed"] for v in out["against"].values())
    return out


# --- fix round 1 (fit_design.FIX_ROUND_1) -------------------------------------------------------

def mean_param_count(fit) -> int:
    """k_fluid: estimated mean parameters of a fitted ladder model (fit_design.FIX_ROUND_1, 5)."""
    k = (N - 1) + int(np.count_nonzero(fit.beta)) + 1 + int(np.count_nonzero(fit.theta))
    k += (N - 1) if fit.circulation_inflow is not None else 0
    k += 2 if fit.mem_gain is not None else 0
    k += 1 if fit.spec.inertia else 0
    k += {"linear": 0, "forchheimer": 1, "carreau": 2}[fit.spec.drag]
    return k + 1 + len(fit.slack["a"])


def match_varx(k_fluid: int, candidates: list[dict]) -> dict:
    """The grid VARX whose mean-parameter count is closest to k_fluid (R42).

    candidates: [{"lags", "ebic_gamma", "n_params", "order"}] in grid order. Ties: fewer
    parameters, then shorter maximum lag, then grid order.
    """
    return min(candidates, key=lambda c: (abs(c["n_params"] - k_fluid), c["n_params"],
                                          max(c["lags"]), c["order"]))


def varx_name(lags, gamma) -> str:
    return "varx_lags" + "-".join(str(int(p)) for p in lags) + f"_g{float(gamma):g}"


def circulation_identifiability(support_c, gains) -> dict:
    """Structural and numerical collinearity of a constant circulation with the intercepts."""
    gains = [abs(float(g)) for g in gains if g is not None]
    structural = len(support_c) == 0
    numerical = bool(gains) and max(gains) < fd.UNIDENTIFIABLE_GAIN
    return {"identifiable": not (structural and numerical),
            "time_varying_conductance_in_support": not structural,
            "max_abs_gain": max(gains) if gains else None,
            "threshold": fd.UNIDENTIFIABLE_GAIN,
            "reason": None if not (structural and numerical) else fd.CIRCULATION_COLLINEAR}


def _tests_text(ks) -> str:
    ks = [k[-1] for k in ks]
    return ("test " if len(ks) == 1 else "tests ") + ", ".join(ks)


def verdict_r41(tests: dict, power: dict, *, era_key: str = "gate",
                not_identified: str | None = None) -> dict:
    """The fix-round-1 verdict (fit_design.FIX_ROUND_1, 1): power belongs to the failing test.

    tests: {"test1".."test4": {"passed": bool | None, "uninformative": bool, ...}}; test 4 is
    read with `era_key`. power: the term's Stage 0 power, which is test 1's (tests 2-4 have
    none). Returns the verdict text and its parts.
    """
    state = {k: tests[k].get("passed") for k in ("test1", "test2", "test3")}
    state["test4"] = tests["test4"].get(era_key)
    uninformative = [k for k in state if tests[k].get("uninformative")]
    for k in uninformative:
        state[k] = None
    passed = [k for k, v in state.items() if v is True]
    failed = [k for k, v in state.items() if v is False]
    unrun = [k for k, v in state.items() if v is None and k not in uninformative]
    p = power.get("power")
    parts = {"passed": passed, "failed": failed, "not_run": unrun, "uninformative": uninformative,
             "power_by_test": {"test1": p, "test2": None, "test3": None, "test4": None}}
    tail = []
    if passed and failed:
        tail.append("passes " + _tests_text(passed))
    if uninformative:
        tail.append(_tests_text(uninformative) + " uninformative (zero power by construction)")
    tail = ("; " + "; ".join(tail)) if tail else ""
    if not_identified:
        return {"label": "not identified", "verdict": f"not identified ({not_identified})",
                **parts}
    if tests["test1"].get("role") == "not identified":
        return {"label": "not identified", "verdict": "not identified (role-swapping)", **parts}
    if len(passed) == 4:
        return {"label": "present", "verdict": "present", **parts}
    unmeasured = [k for k in failed if k != "test1" or p is None]
    if "test1" in failed and p is not None and p >= fd.POWER_TARGET:
        rest = (f"; also fails {_tests_text(unmeasured)} (power unmeasured)"
                if unmeasured else "")
        return {"label": "absent",
                "verdict": f"absent (tested: test 1 failed; {power_text(power)}{rest}{tail})",
                **parts}
    if "test1" in failed and p is not None:
        rest = (f"; {_tests_text(unmeasured)} failed, power unmeasured" if unmeasured else "")
        return {"label": "not testable",
                "verdict": f"not testable (test 1 failed; Stage 0 power {p:.3g} < "
                           f"{fd.POWER_TARGET} at {power['setting']}{rest}{tail})", **parts}
    if failed:
        return {"label": "fails gate",
                "verdict": f"fails gate: {_tests_text(failed)} (power unmeasured){tail}", **parts}
    why = "; ".join(f"{k}: {tests[k].get('reason', 'not run')}" for k in unrun)
    return {"label": "not testable", "verdict": f"not testable ({why}{tail})", **parts}


def quarters_in_window(values) -> bool:
    """True when no quarter label in `values` lies after the fit window."""
    last = quarter_index(fd.LAST_QUARTER)
    return all(quarter_index(q) <= last for q in values)
