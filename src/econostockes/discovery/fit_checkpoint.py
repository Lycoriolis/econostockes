"""Task 7 checkpoint for Task 9: the M1 / M2 parameters and how they enter fluidnet.

M1 (the discovered ladder at its gated rung) and M2 (Darcy with kappa rho feedback plus
sources) are fitted unpenalised on the full fit window by `fit_models.fit_ladder`; definitions
in `fit_design`. The mapping to `fluidnet.simulate_batch` is checked by a deterministic
one-quarter round trip (noise off) in tests/discovery/test_run_fit.py.
"""

from econostockes.discovery import fit_design as fd
from econostockes.discovery.fit_models import N, ModelSpec, Settings, fit_ladder

# fluidnet simulates the 8 sectors only (no slack node). The fitted law's inflow of sector i is
# fluidnet's inflow minus J_9 / 8 (the slack node's equal share), so the slack enters outside
# fluidnet: add -J_9,t / 8 to every sector's inflow, and pass source S_t + J_9,t / 8 so that
# fluidnet's continuity rho_t = (1 - g_t) rho_{t-1} - J_t + S_t holds for the full inflow.
SLACK_RULE = ("fluidnet has no slack node: J_i,t = J_fluidnet_i,t - J_9,t / 8 for every sector "
              "(added outside fluidnet), and fluidnet's source is S_t + J_9,t / 8 so that its "
              "continuity holds for the full inflow; J_9 follows an AR(p) (slack_ar)")


def fluidnet_mapping(params: dict, stds: dict, means: dict) -> dict:
    """How the parameters enter fluidnet.simulate_batch (no array is stored: the inputs are the
    contenders rebuilt with the frozen standardisation)."""
    phi = [k for k in params["phi_names"] if k != "net_fin_worth_gdp"]
    beta = [b for k, b in zip(params["phi_names"], params["beta"]) if k != "net_fin_worth_gdp"]
    return {
        "alpha": params["alpha"], "kappa": params["kappa"] or 0.0,
        "x_phi": {"names": phi, "standardisation": "(x - mean) / sd, frozen",
                  "means": {k: means[k] for k in phi}, "sds": {k: stds[k] for k in phi}},
        "beta": beta,
        "conductance": {"formula": "c_ij,t = theta0 w_ij + sum_m theta_m C_m,ij,t (C_m the "
                                   "standardised edge contenders x / sd; diagonal 0)",
                        "theta0": params["theta0"], "names": params["c_names"],
                        "theta": params["theta"], "sds": {k: stds[k] for k in params["c_names"]}},
        "tau": params["tau"],
        "curl": None if params["circulation_inflow"] is None else
        [[(ri - rj) / N for rj in params["circulation_inflow"]]
         for ri in params["circulation_inflow"]],
        "strain": None if params["mem_gain"] is None else
        {"formula": "E_ij = x_j - x_i of the standardised strain contender",
         "name": params["strain_name"], "mem_gain": params["mem_gain"],
         "mem_tau": params["mem_tau"]},
        "drag": params["drag"], "drag_beta": params["drag_beta"],
        "carreau_ratio": params["carreau_ratio"], "carreau_scale": params["carreau_scale"],
        "carreau_index": params["carreau_index"],
        "temperature": params["temperature"],
        "slack": {"formula": SLACK_RULE, **params["slack_ar"]},
        "row_convention": "row t of every input is what the law uses in quarter t (contenders "
                          "are already lagged; rho_{t-1} enters through kappa)"}


def checkpoint(panel, cs, terms: dict, settings: Settings) -> dict:
    present = lambda names: [k for k in names if terms[k]["verdict"] == "present"]
    phi, c, heat = present(fd.PHI_NAMES), present(fd.C_NAMES), present(fd.T_NAMES)
    order = ["forchheimer", "carreau", "inertia", "memory", "circulation"]
    higher = [t for t in order if terms[t]["verdict"] == "present"]
    gated = higher[0] if higher else ("rung1" if terms["rung1"]["verdict"] == "present"
                                      else None)
    kw = {}
    if gated in ("forchheimer", "carreau"):
        kw["drag"] = gated
    elif gated == "inertia":
        kw["inertia"] = True
    elif gated in ("memory", "circulation"):
        kw["memory"] = terms["memory"]["verdict"] == "present"
        kw["circulation"] = terms["circulation"]["verdict"] == "present"
    m1 = ModelSpec("M1", tuple(phi), tuple(c), select=False, heat=tuple(heat), edge_noise=True,
                   **kw)
    m2 = ModelSpec("M2", tuple(["net_fin_worth_gdp"] + [k for k in phi
                                                        if k != "net_fin_worth_gdp"]),
                   tuple(c), select=False, edge_noise=True)
    out = {"definitions": {
        "M1": "discovered ladder at its gated rung: unpenalised full-sample fit on the present "
              "potential and conductance contenders, the present higher-rung terms of the "
              "highest gated rung, and the present temperature contenders (constant T_0 "
              "when none)",
        "M2": "Darcy with kappa rho feedback plus sources: unpenalised full-sample fit on "
              "net_fin_worth_gdp and the present potential and conductance contenders, "
              "constant temperature T_0"},
        "gated_rung": gated, "present_higher_terms": higher,
        "not_combined": higher[1:] if len(higher) > 1 else []}
    for spec in (m1, m2):
        fit = fit_ladder(panel, cs, spec, settings)
        params = fit.parameters()
        out[spec.name] = {"parameters": params,
                          "fluidnet": fluidnet_mapping(params, cs.stats.stds, cs.stats.means)}
    out["standardisation"] = "results/discovery/frozen_config.json, key standardisation"
    out["sources"] = ("S_t, g_t and the Baa spread are exogenous (Z.1 / FRED); forward "
                      "simulation must forecast them and every contender the law needs with "
                      "the shared forecaster (forecast.py) from t0 information")
    return out
