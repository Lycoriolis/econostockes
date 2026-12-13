"""The several-banks experiment, layers 0-2 (plan A; spec
docs/superpowers/specs/2026-11-24-several-banks-design.md, sections 6-7).

Every arm is rung 7 of the causal-credit ladder (`credit_causes`, bank failure "bankrupt") with a
`BankingConfig`:

- `one_bank`: `BankingConfig()`, today's model (the bit-identity check);
- `one_bank_cb`: one bank with the treasury at the central bank, own-creditor bail-in and the
  guarantee fund, so layer 0's step against it changes only the number of banks (ruling S12);
- `layer0`: ten banks (2 national: all footprints national), the fund on;
- `layer1`: plus clearing (month-end netting, the standing facility);
- `layer2`: `bank_calibration.LAYER2` with the calibrated `switch_cost` (mixed footprints,
  choice, second lender, exposure cap 0.25, main-bank pricing, deposit rates);
- `layer2_banks3`, `layer2_banks5`: layer 2 with 3 or 5 banks, 2 national;
- `one_bank_cb_payout_off`, `layer0_payout_off`: `one_bank_cb` and `layer0` with rung 7's
  `payout_above_target` off (`MoneyConfig`), so the layer-0 step of the pair tests whether the
  per-bank payout rule drives the step in bank equity.

Five fresh seeds (0-4; the calibration used 100-104), paired by seed (same graph and generator
keys). Measures are means over the second half of each run; `summary[arm][field]` is the mean,
sd (ddof 1) and n over the seeds where the field is finite; `steps[arm]` the seed-paired
differences against `baseline_of(arm)`. `one_bank` is checked against the `banking=None` run
of rung 7 on every seed (total money, homes, employers). Firm defaults count firms
(`MonetaryRecord.firm_defaults` counts heads), and firm and household refusals are kept apart.
`exposure[arm]` pools over seeds the firm loans of the window, each as the lender's claim on
the borrower just after lending (`Economy._exposure`: firm debt, suspense and household debt
there, the measure the cap reads) over the lender's equity then (the large-exposure cap binds
at 0.25). `kept_first_bank_share` is the share of household accounts that never switched over
their household months (`household_months`, fewer than the run's: almost every agent heads a
staffed firm at some point), so the 120-month figure to set against the evidence is
`kept_first_bank_share_120m_implied`, (1 - hh_switching_rate)^10.
The deposit rate and its pass-through are null where `deposit_rates` is off. The class hazards
outside lenders price on (`Economy._class_hazard`, read after each window month, no draw) are
window means with the share of months at or above `firm_pd_target`; null without main-bank
pricing. Month-120 guarantee-fund fields (`*_end`) are read from the last bank record and the
final banks: covered deposits, the fund and deposits over covered deposits, and the premium
multiplier (`dgs.risk_multiplier` on month-end equity and loans): its mean over the banks, the
share of banks at 3/4, and per bank in `per_bank`.
Nothing is tuned: the numbers are reported against the report's check table (`TARGETS`).

Usage: uv run python -m experiments.money.several_banks [--quick] [--workers 8] [--out results]
"""

import argparse
import dataclasses
import json
import math
import pathlib
import time
from fractions import Fraction

import numpy as np

from econostockes.banking import (
    CALIBRATED_SWITCH_COST,
    DEPOSIT_COVER_COINS,
    REVIEW_TRIGGERS,
    BankingConfig,
)
from econostockes.banking_measures import (
    banks_per_borrowing_firm,
    concentration,
    insured_share,
    household_months,
    kept_first_bank_share,
    main_bank_credit_share,
    pass_through_beta,
    per_bank_credit_and_losses,
    reserves_to_deposits,
    switching_rate,
)
from econostockes.dgs import risk_multiplier
from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.money import MoneyConfig
from econostockes.policy import MIXED_ECONOMY_POLICY
from econostockes.system import SYSTEMS
from experiments.money.bank_calibration import LAYER2, SWITCH_TARGET
from experiments.money.bank_calibration import SEEDS as CALIBRATION_SEEDS
from experiments.money.credit_causes import FULL, QUICK, SEEDS, TOP_RUNG, _mean_sd, _row
from experiments.money.credit_causes import arm_config as rung_config
from experiments.money.money_smoke import DENSITY, _clean, _nanmean
from experiments.common import add_common_args, log, run_pool

_TEN = dict(n_banks=10, treasury_at_cb=True, bail_in_rule="own_creditors")
_BANKING = {
    "one_bank": {},
    "one_bank_cb": dict(treasury_at_cb=True, bail_in_rule="own_creditors", dgs_enabled=True),
    "layer0": dict(_TEN, bank_footprints="national", dgs_enabled=True),
    "layer1": dict(_TEN, bank_footprints="national", dgs_enabled=True, clearing_enabled=True),
    "layer2": dict(LAYER2),
    "layer2_banks3": dict(LAYER2, n_banks=3, n_national_banks=2),
    "layer2_banks5": dict(LAYER2, n_banks=5, n_national_banks=2),
}
_PAYOUT_OFF = {"one_bank_cb_payout_off": "one_bank_cb", "layer0_payout_off": "layer0"}
_BANKING |= {arm: _BANKING[of] for arm, of in _PAYOUT_OFF.items()}
ARMS = tuple(_BANKING)
_BASELINE = {"one_bank": None, "one_bank_cb": "one_bank", "layer0": "one_bank_cb",
             "layer1": "layer0", "layer2": "layer1", "layer2_banks3": "layer2",
             "layer2_banks5": "layer2", "one_bank_cb_payout_off": "one_bank",
             "layer0_payout_off": "one_bank_cb_payout_off"}
EXPOSURE_CAP = 0.25
_P_STAR = rung_config(TOP_RUNG)[1].firm_pd_target  # the outside price's cap, every arm
QUANTILES = (0.5, 0.9, 0.99)

# The report's check table ("Build in seven layers", reports/Several banks for the ABM.md),
# binding through spec section 7; the rows layers 0-2 can measure, and the rest marked deferred.
_CMA = ("https://assets.publishing.service.gov.uk/media/57a8c0fb40f0b608a7000002/"
        "summary-of-final-report-retail-banking-investigation.pdf")
TARGETS = [
    {"check": "M + E - L = M0 + E0 + C and R_b + L_b = D_b + A_b + E_b every month",
     "target": "exact", "type": "code", "source": "identity", "fields": ["checks.identity_exact"]},
    {"check": "n_banks 1 vs today", "target": "bit-identical per seed", "type": "code",
     "source": "regression rule", "fields": ["checks.one_bank_matches_rung7"]},
    {"check": "sum of net settlement positions (incl. treasury, CB)", "target": "0 every month",
     "type": "code", "source": "clearing ledger", "fields": ["checks.net_sum_zero"]},
    {"check": "covered balances cut in any bail-in", "target": "0 coins", "type": "code",
     "source": "https://www.legislation.gov.uk/eudr/2014/59/article/44",
     "fields": ["checks.covered_never_cut"]},
    {"check": "household bank switching", "target": "3-5%/yr (0.25-0.43%/mo)",
     "type": "calibration", "source": _CMA + "; https://commission.europa.eu/system/files/"
     "2021-03/mms-overview-report-19-20_en.pdf", "fields": ["banking.hh_switching_rate"]},
    {"check": "households keeping their first bank over 120 months",
     "target": "over half (about 74% at 3%/yr)", "type": "calibration", "source": _CMA,
     "fields": ["banking.kept_first_bank_share_120m_implied", "banking.kept_first_bank_share",
                "banking.household_months"],
     "note": "like-for-like: (1 - hh_switching_rate)^10, the 120-month survival the window's "
             "switching hazard implies; kept_first_bank_share is the share that never switched "
             "over its household months (mean household_months, below 120: almost every agent "
             "heads a staffed firm at some point), not a 120-month figure"},
    {"check": "firm main-bank switching; banks per borrowing firm; credit from main bank",
     "target": "about 4%/yr; about 1.0-1.3; about 90%", "type": "calibration",
     "source": _CMA + "; https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2826~cbbb571758.en.pdf",
     "fields": ["banking.firm_switching_rate", "banking.banks_per_borrowing_firm",
                "banking.main_bank_credit_share", "banking.main_bank_new_loan_share"]},
    {"check": "CR5 of assets; HHI",
     "target": "about 69% (34-95%); about 1,334 at the 69% example shares (computed)",
     "type": "calibration", "source": "https://www.ecb.europa.eu/press/pr/date/2026/html/"
     "ecb.pr260612~ab34769159.it.html", "fields": ["banking.cr5", "banking.hhi"]},
    {"check": "deposit-rate beta (bills regime)", "target": "0-0.4; sight about 0.25",
     "type": "calibration", "source": "https://www.nber.org/papers/w22152; https://www.ecb."
     "europa.eu/pub/pdf/scpwps/ecb.wp3255~7622aab746.en.pdf",
     "fields": ["banking.pass_through_beta", "banking.deposit_rate"],
     "note": "natural regime here; the bills regime is deferred (layers 5-6)"},
    {"check": "uninsured share after a 1 pp PD gap", "target": "about -12%; insured about 0",
     "type": "calibration", "source": "https://conference.nber.org/confer/2016/SI2016/CF/"
     "Egan_Hortacsu_Matvos.pdf", "fields": ["banking.insured_share"],
     "note": "no PD-gap experiment in plan A; the insured share is reported"},
    {"check": "reserves / deposits; facility use in calm months",
     "target": "natural about 94% (report); bills about 15%; rare", "type": "calibration",
     "source": "https://www.federalreserve.gov/releases/h41/20261001/h41.pdf; "
     "https://www.federalreserve.gov/releases/h8/20261030/h8.pdf",
     "fields": ["banking.reserves_to_deposits", "banking.facility_draws"]},
    {"check": "interbank claims / bank assets (bills regime)",
     "target": "about 2%; about 0 in natural", "type": "calibration",
     "source": "https://libertystreeteconomics.newyorkfed.org/?p=25235; "
     "https://www.newyorkfed.org/research/staff_reports/sr840", "fields": [],
     "note": "no interbank market in plan A (layer 6): 0 by construction"},
    {"check": "bank failure rate", "target": "<0.1%/yr calm; <=2%/yr stress",
     "type": "calibration", "source": "https://fdic.gov/analysis/quarterly-banking-profile/"
     "fdic-quarterly/2014-vol8-2/article1.pdf",
     "fields": ["bank_failures", "banking.failure_rate_per_bank_year",
                "banking.insolvent_bank_months"]},
    {"check": "guarantee fund at steady state", "target": "about 0.8% of covered deposits",
     "type": "code + calibration", "source": "https://eba.europa.eu/publications-and-media/"
     "press-releases/eba-observes-eu-deposit-guarantee-scheme-funds-protect-depositors-against-"
     "bank-failures-have-reached", "fields": ["banking.fund_to_covered", "banking.fund_created"]},
    {"check": "share of failures resolved by P&A; fund loss / failed-bank assets; run size and "
     "destination; entry; direct cascade; interbank spread under stress",
     "target": "see report", "type": "calibration", "source": "reports/Several banks for the "
     "ABM.md", "fields": [], "note": "layers 3-6 (plan B and later)"},
]


def arm_config(arm: str) -> tuple[dict, MoneyConfig, BankingConfig]:
    """The `EconomyConfig` keyword arguments, `MoneyConfig` (rung 7, `payout_above_target` off
    in the payout-off arms) and `BankingConfig` of one arm."""
    if arm not in _BANKING:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    econ, money = rung_config(TOP_RUNG)
    if arm in _PAYOUT_OFF:
        money = dataclasses.replace(money, payout_above_target=False)
    return econ, money, BankingConfig(**_BANKING[arm])


def baseline_of(arm: str) -> str | None:
    """The arm a step is measured against: the layer before; layer 0 against `one_bank_cb`
    (S12); the 3- and 5-bank arms against `layer2`; the payout-off pair as its payout-on twin
    (`one_bank_cb_payout_off` against `one_bank`, `layer0_payout_off` against
    `one_bank_cb_payout_off`)."""
    if arm not in _BASELINE:
        raise ValueError(f"arm must be one of {ARMS}, got {arm!r}")
    return _BASELINE[arm]


def _build(seed: int, size: dict, econ: dict, money: MoneyConfig,
           banking: BankingConfig | None) -> Economy:
    """`credit_causes._build`'s setup (same graph and generator keys) with `banking`."""
    graph = build_graph(size["n_nodes"], "random", np.random.default_rng([seed, 0]),
                        density=DENSITY)
    rng = np.random.default_rng([seed, 1])
    return Economy(EconomyConfig(n_agents=size["n_agents"], **econ), graph, rng,
                   MIXED_ECONOMY_POLICY, system=SYSTEMS["capitalism"], money_config=money,
                   banking=banking)


def _instrument(economy: Economy) -> tuple[list[list[int]], list[list[tuple]]]:
    """Measurement only (no draw, no change to any amount): wrap each bank's
    `lend_household` to tally the principal lent to households, and the economy's `_lend_firm`
    to note each firm loan as (main bank lent, amount, lender's claim on the borrower after the
    loan, `Economy._exposure` as the cap reads it, / its equity then). The last entry of each
    list is the current month's."""
    hh: list[list[int]] = [[]]
    firm: list[list[tuple]] = [[]]
    for bank in economy.banks:
        def counted(agent, principal, rate_ppb, term, _lend=bank.lend_household):
            hh[-1].append(int(principal))
            return _lend(agent, principal, rate_ppb, term)
        bank.lend_household = counted
    lend_firm = economy._lend_firm

    def noted(head, b, amount):
        main = economy._main_bank(head) == b
        lend_firm(head, b, amount)
        lender = economy.banks[b]
        equity = int(lender.equity)
        ratio = economy._exposure(b, head) / equity if equity > 0 else math.inf
        firm[-1].append((bool(main), int(amount), ratio))

    economy._lend_firm = noted
    return hh, firm


def _banking_row(records: list, first_bank: np.ndarray, had_debt: list, firm_loans: list,
                 banking: BankingConfig, hazards: list,
                 multipliers: list) -> tuple[dict, dict, list[float]]:
    """Banking measures (second-half means unless named), per-bank lists, and the window's
    firm-loan exposure ratios. The deposit rate and its pass-through are NaN where
    `deposit_rates` is off (no rate is set, so 0 is not a measurement); the class hazards
    (`hazards`, one (young, old) pair per window month) NaN without main-bank pricing;
    `multipliers` are the final banks' premium multipliers."""
    n_banks = banking.n_banks
    half = len(records) // 2
    window = records[half:]
    ms = [r.monetary for r in window]
    bs = [m.banks for m in ms]
    all_banks = [r.monetary.banks for r in records]
    on = bs[0] is not None
    loans = [t for month in firm_loans for t in month]
    lent = sum(a for _, a, _ in loans)
    ratios = [x for _, _, x in loans]
    finite = np.array([x for x in ratios if math.isfinite(x)])
    row = {
        "banks_per_borrowing_firm": banks_per_borrowing_firm(had_debt),
        "main_bank_new_loan_share": (sum(a for m, a, _ in loans if m) / lent) if lent
        else math.nan,
        "firm_new_loans": lent,
        "firm_new_loan_count": len(loans),
        "firm_loans_lender_equity_nonpositive": len(ratios) - int(finite.size),
        "exposure_share_above_cap": float(np.mean(finite > EXPOSURE_CAP)) if finite.size
        else math.nan,
        "exposure_max": float(finite.max()) if finite.size else math.nan,
        **{f"exposure_p{round(q * 100)}": float(np.quantile(finite, q)) if finite.size
           else math.nan for q in QUANTILES},
        "policy_rate_mean": _nanmean(m.policy_rate for m in ms),
        "policy_rate_sd": float(np.std([m.policy_rate for m in ms])),
        "firm_loss_share_system": _ratio_sum(ms, "firm_write_offs",
                                             ("firm_write_offs", "hh_write_offs")),
        "dgs_premium": int(sum(m.dgs_premium for m in ms)),
        "deposit_interest": int(sum(m.deposit_interest for m in ms)),
    }
    if not on:  # one bank, BankingConfig(): no BanksRecord; one bank holds every asset
        row |= {"cr5": 1.0, "hhi": 10000.0}
        per = {"loans": [_nanmean(m.loans for m in ms)],
               "new_loans": [int(sum(m.new_loans for m in ms))],
               "firm_write_offs": [int(sum(m.firm_write_offs for m in ms))],
               "hh_write_offs": [int(sum(m.hh_write_offs for m in ms))]}
        per["firm_loss_share"] = [row["firm_loss_share_system"]]
        return row, per, ratios
    conc = [concentration(b.reserves + b.loans) for b in bs]
    dconc = [concentration(b.deposits) for b in bs]
    failures = int(sum(r.monetary.bank_failures for r in records))
    row |= {
        "cr5": _nanmean(c[0] for c in conc),
        "hhi": _nanmean(c[1] for c in conc),
        "deposit_cr5": _nanmean(c[0] for c in dconc),
        "deposit_hhi": _nanmean(c[1] for c in dconc),
        "largest_bank_asset_share": _nanmean(
            float((b.reserves + b.loans).max() / (b.reserves + b.loans).sum()) for b in bs),
        "deposit_rate": _nanmean(float(np.mean(b.deposit_rate)) for b in bs)
        if banking.deposit_rates else math.nan,
        "pass_through_beta": pass_through_beta([b.deposit_rate for b in bs],
                                               [m.policy_rate for m in ms])
        if banking.deposit_rates else math.nan,
        "reserves_to_deposits": _nanmean(reserves_to_deposits(b) for b in bs),
        "min_bank_reserves": int(min(int(b.reserves.min()) for b in bs)),
        "min_bank_reserves_run": int(min(int(b.reserves.min()) for b in all_banks)),
        "banks_negative_reserves_months": int(sum(int((b.reserves < 0).sum())
                                                  for b in all_banks)),
        "gross_cleared": _nanmean(b.gross_cleared for b in bs),
        "facility_draws": int(sum(int(b.facility_draws.sum()) for b in all_banks)),
        "illiquid_bank_months": int(sum(int(b.illiquid.sum()) for b in all_banks)),
        "slf_interest": int(sum(int(b.slf_interest.sum()) for b in all_banks)),
        "hh_switching_rate": switching_rate(records, "households", start=half),
        "firm_switching_rate": switching_rate(records, "firms", start=half),
        "kept_first_bank_share": kept_first_bank_share(records, first_bank),
        "household_months": household_months(records, first_bank),
        "reviews": int(sum(b.reviews for b in bs)),
        **{f"trigger_reviews.{t}": int(sum(int(b.trigger_reviews[i]) for b in bs))
           for i, t in enumerate(REVIEW_TRIGGERS)},
        "hh_switches": int(sum(b.hh_switches for b in bs)),
        "firm_switches": int(sum(b.firm_switches for b in bs)),
        "main_bank_credit_share": _ratio_sum(bs, "main_bank_debt", ("firm_debt_total",)),
        "main_bank_credit_share_monthly": _nanmean(main_bank_credit_share(b) for b in bs),
        "second_bank_debt": _nanmean(b.second_bank_debt for b in bs),
        "firms_two_banks": _nanmean(b.firms_two_banks for b in bs),
        "firm_refusals": int(sum(b.firm_refusals for b in bs)),
        "hh_refusals": int(sum(b.hh_refusals for b in bs)),
        "insured_share": _nanmean(insured_share(b) for b in bs),
        "fund_to_covered": _nanmean(b.dgs_fund / b.covered_deposits if b.covered_deposits
                                    else math.nan for b in bs),
        "dgs_fund": int(bs[-1].dgs_fund),
        "fund_debt": int(bs[-1].fund_debt),
        "fund_created": int(bs[-1].fund_created),
        "fund_paid": int(sum(int(b.fund_paid.sum()) for b in all_banks)),
        "cover": int(bs[-1].cover),
        "covered_deposits_end": int(bs[-1].covered_deposits),
        "fund_to_covered_end": bs[-1].dgs_fund / bs[-1].covered_deposits
        if bs[-1].covered_deposits else math.nan,
        "deposits_to_covered_end": int(bs[-1].deposits.sum()) / bs[-1].covered_deposits
        if bs[-1].covered_deposits else math.nan,
        "premium_multiplier_end": float(np.mean([float(m) for m in multipliers]))
        if banking.dgs_enabled else math.nan,
        "premium_multiplier_3_4_share_end": float(
            np.mean([m == Fraction(3, 4) for m in multipliers])) if banking.dgs_enabled
        else math.nan,
        "insolvent_bank_months": int(sum(int(b.insolvent.sum()) for b in all_banks)),
        "failure_rate_per_bank_year": failures / (n_banks * len(records) / 12),
        "max_abs_book_gap": int(max(int(np.abs(b.book_gap).max()) for b in all_banks)),
        "max_abs_net_sum": int(max(abs(int(b.net_sum)) for b in all_banks)),
        "insured_cut": int(sum(int(b.insured_cut) for b in all_banks)),
    }
    # the 120-month survival the window's household switching hazard implies (like-for-like
    # with the evidence that over half keep their bank for 10 years)
    row["kept_first_bank_share_120m_implied"] = (1 - row["hh_switching_rate"]) ** 10
    for k, cls in enumerate(("young", "old")):
        h = [pair[k] for pair in hazards]
        row[f"class_hazard_{cls}"] = float(np.mean(h)) if banking.main_bank_pricing else math.nan
        row[f"class_hazard_{cls}_at_cap_share"] = (float(np.mean([x >= _P_STAR for x in h]))
                                                   if banking.main_bank_pricing else math.nan)
    per = {k: np.asarray(v).tolist() for k, v in per_bank_credit_and_losses(window).items()}
    per["asset_share"] = np.mean([(b.reserves + b.loans) / (b.reserves + b.loans).sum()
                                  for b in bs], axis=0).tolist()
    per["deposit_share"] = np.mean([b.deposits / max(int(b.deposits.sum()), 1)
                                    for b in bs], axis=0).tolist()
    per["min_reserves"] = np.min([b.reserves for b in all_banks], axis=0).tolist()
    per["insolvent_months"] = np.sum([b.insolvent for b in all_banks], axis=0).tolist()
    per["premium_multiplier_end"] = [float(m) for m in multipliers] if banking.dgs_enabled \
        else [math.nan] * n_banks
    return row, per, ratios


def _ratio_sum(items, num: str, dens: tuple[str, ...]) -> float:
    n = sum(int(getattr(m, num)) for m in items)
    d = sum(int(getattr(m, k)) for m in items for k in dens)
    return n / d if d else math.nan


def _run_one(task: tuple) -> dict:
    """One arm and seed, or the `banking=None` control of rung 7 when arm is None."""
    arm, seed, size = task
    started = time.perf_counter()
    if arm is None:
        econ, money = rung_config(TOP_RUNG)
        economy = _build(seed, size, econ, money, None)
        for _ in range(size["months"]):
            economy.step_month()
        return {"row": None, "final": _final(economy),
                "seconds": time.perf_counter() - started}
    econ, money, banking = arm_config(arm)
    economy = _build(seed, size, econ, money, banking)
    first_bank = economy.deposit_bank.copy()
    hh, firm = _instrument(economy)
    half = size["months"] // 2
    records, had_debt, hazards = [], [], []
    for month in range(size["months"]):
        records.append(economy.step_month())
        if month >= half:
            had_debt.append(np.array([bank.firm_had_debt for bank in economy.banks]))
            # read-only: the hazards an outside lender prices on next month
            hazards.append((economy._class_hazard(True), economy._class_hazard(False)))
        hh.append([])
        firm.append([])
    row = _row(records, hh[:-1])
    gaps = [int(r.monetary.identity_gap) for r in records]
    multipliers = [risk_multiplier(bank.equity, bank.loans, money.capital_ratio_min,
                                   money.capital_target_ratio) for bank in economy.banks]
    row["banking"], per_bank, ratios = _banking_row(records, first_bank, had_debt,
                                                    firm[half:-1], banking, hazards,
                                                    multipliers)
    row["max_abs_identity_gap"] = max(abs(g) for g in gaps)
    return {"row": row, "per_bank": per_bank, "ratios": ratios, "final": _final(economy),
            "seconds": time.perf_counter() - started}


def _final(economy: Economy) -> tuple:
    return int(economy.total_money()), economy.home.copy(), economy.employer.copy()


def _flat(row: dict) -> dict:
    """Numeric fields of a row, nested dicts as `<key>.<name>`."""
    out = {}
    for k, v in row.items():
        if isinstance(v, dict):
            out |= {f"{k}.{n}": x for n, x in v.items()}
        else:
            out[k] = v
    return out


def _summary(rows: list[dict]) -> dict:
    flat = [_flat(r) for r in rows]
    return {k: _mean_sd(f.get(k) for f in flat) for k in flat[0]}


def _steps(rows: list[dict], base: list[dict]) -> dict:
    """Seed-paired differences over the seeds where both are finite."""
    a, b = [_flat(r) for r in rows], [_flat(r) for r in base]
    out = {}
    for k in a[0]:
        if k not in b[0]:
            continue
        d = [x[k] - y[k] for x, y in zip(a, b)
             if x.get(k) is not None and y.get(k) is not None
             and math.isfinite(x[k]) and math.isfinite(y[k])]
        out[k] = _mean_sd(d)
    return out


def _per_bank_summary(per: list[dict]) -> dict:
    """Per field, one {mean, sd, n} per bank index over seeds."""
    return {k: [_mean_sd(p[k][i] for p in per) for i in range(len(per[0][k]))]
            for k in per[0]}


def _exposure(ratios: list[float]) -> dict:
    """The pooled distribution of firm loan / lender equity (finite ratios)."""
    v = np.array([x for x in ratios if math.isfinite(x)])
    out = {"n": int(v.size), "nonpositive_equity": len(ratios) - int(v.size),
           "share_above_cap": float(np.mean(v > EXPOSURE_CAP)) if v.size else math.nan,
           "mean": float(v.mean()) if v.size else math.nan,
           "max": float(v.max()) if v.size else math.nan}
    for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99):
        out[f"p{round(q * 100)}"] = float(np.quantile(v, q)) if v.size else math.nan
    edges = [0, 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.5, 1.0, math.inf]
    counts, _ = np.histogram(v, bins=edges)
    out["histogram"] = {"edges": edges[:-1] + ["inf"], "counts": counts.tolist()}
    return out


def _calibration(out_dir: pathlib.Path) -> dict:
    files = {}
    for name in ("bank_switch_cost.json", "bank_cover.json", "bank_calibration.json"):
        path = out_dir / name
        files[name] = json.loads(path.read_text()) if path.exists() else None
    return {"seeds": CALIBRATION_SEEDS, "switch_cost": CALIBRATED_SWITCH_COST,
            "switch_target": SWITCH_TARGET, "deposit_cover": DEPOSIT_COVER_COINS,
            "source": "experiments/bank_calibration.py (cover, switch); "
                      "econostockes.banking constants", "files": files}


def run_experiment(out_dir: pathlib.Path, *, quick: bool = False,
                   seeds: tuple[int, ...] = SEEDS, workers: int = 1,
                   arms: tuple[str, ...] | None = None) -> dict:
    """Run every arm on every seed; write `several_banks.json` into `out_dir`.

    Seeds must be fresh (none of the calibration seeds). `workers` processes run in parallel;
    results do not depend on it."""
    size = QUICK if quick else FULL
    arms = ARMS if arms is None else tuple(arms)
    for arm in arms:
        arm_config(arm)
    seeds = tuple(int(s) for s in seeds)
    if set(seeds) & set(CALIBRATION_SEEDS):
        raise ValueError(f"seeds must not include the calibration seeds {CALIBRATION_SEEDS}, "
                         f"got {seeds}")
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    tasks = [(arm, s, size) for arm in arms for s in seeds]
    if "one_bank" in arms:
        tasks += [(None, s, size) for s in seeds]
    outputs = run_pool(_run_one, tasks, workers, started)
    by_task = dict(zip(((t[0], t[1]) for t in tasks), outputs))
    rows = {arm: [by_task[(arm, s)]["row"] for s in seeds] for arm in arms}
    summary = {arm: _summary(r) for arm, r in rows.items()}
    steps = {arm: _steps(rows[arm], rows[baseline_of(arm)]) for arm in arms
             if baseline_of(arm) in rows}
    per_bank = {arm: _per_bank_summary([by_task[(arm, s)]["per_bank"] for s in seeds])
                for arm in arms}
    exposure = {arm: _exposure([x for s in seeds for x in by_task[(arm, s)]["ratios"]])
                for arm in arms}
    flat = [_flat(r) for arm in arms for r in rows[arm]]
    banked = [f for f in flat if "banking.max_abs_net_sum" in f]
    dgs = [f for arm in arms if arm_config(arm)[2].dgs_enabled
           for f in (_flat(r) for r in rows[arm])]
    checks = {
        "identity_exact": all(f["max_abs_identity_gap"] == 0
                              and f.get("banking.max_abs_book_gap", 0) == 0 for f in flat),
        "net_sum_zero": all(f["banking.max_abs_net_sum"] == 0 for f in banked) if banked
        else None,
        "one_bank_matches_rung7": None,
        "covered_never_cut": all(f["banking.insured_cut"] == 0 for f in dgs) if dgs else None,
    }
    if "one_bank" in arms:
        checks["one_bank_matches_rung7"] = all(
            got[0] == want[0] and np.array_equal(got[1], want[1])
            and np.array_equal(got[2], want[2])
            for got, want in (((by_task[("one_bank", s)]["final"], by_task[(None, s)]["final"])
                               for s in seeds)))
    result = _clean({
        "size": size, "seeds": seeds, "window": [size["months"] // 2, size["months"]],
        "arms": arms, "baselines": {arm: baseline_of(arm) for arm in arms},
        "banking": {arm: _BANKING[arm] for arm in arms}, "rows": rows, "summary": summary,
        "steps": steps, "per_bank": per_bank, "exposure": exposure, "checks": checks,
        "targets": TARGETS, "calibration": _calibration(out_dir),
        "run_seconds": {f"{t[0]}/{t[1]}": by_task[(t[0], t[1])]["seconds"] for t in tasks},
        "wall_time_s": time.perf_counter() - started,
    })
    (out_dir / "several_banks.json").write_text(json.dumps(result, indent=2))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    args = parser.parse_args()
    result = run_experiment(args.out, quick=args.quick, workers=args.workers)
    log(f"wall time {result['wall_time_s']:.1f} s; checks {result['checks']}")


if __name__ == "__main__":
    main()
