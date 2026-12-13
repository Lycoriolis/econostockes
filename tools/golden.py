"""Run fingerprints: the exactness check of the consolidation refactor (design section 5.1).

`state_digest(obj)` is a sha256 over a canonical walk of an object's whole state: for an
`Economy`, every attribute it holds (the per-agent and per-firm arrays, the configs, the
generator's state, the banks, the books and whatever else hangs off it); for a `MonthRecord`,
every field and every sub-record. NaN hashes as one fixed value, so NaN fields compare equal.
Nothing is hashed by address: an object met twice on the walk is hashed by its position on the
walk the first time it was met, and a type the walk cannot reach without its address raises
`TypeError`.

`CASES` holds about twenty small economies (300 to 500 agents, seed 0) that between them switch
on every family of spec 5.1, and `run_digests(name, months)` steps one of them, feeding after
each month the digests of the economy and of the month's record into one running sha256.

    uv run python -m tools.golden fingerprints record   # write tests/golden/fingerprints.json
    uv run python -m tools.golden fingerprints check    # compare against it

`EXPERIMENTS` lists every command of the README's results table, plus `experiments/money/money_smoke.py`,
as (module, arguments); `TRACES` the six `trace_*.py` scripts with the arguments that read the
full JSONs in `results/`. Both are run as modules from the repository root.

    uv run python -m tools.golden experiments record    # the quick outputs -> results/golden/
    uv run python -m tools.golden experiments check     # rerun into a temporary folder, compare
    uv run python -m tools.golden traces record|check   # stdout and exit code of each trace
    ... check --map OLD=NEW                             # run module OLD as NEW, compare with OLD's record

The commands of `EXPERIMENTS` run in the README's order into one folder, as the README says:
later ones read earlier output for their cross-checks. What each command wrote or rewrote is kept
under `results/golden/experiments/<name>/`.
"""

import argparse
import collections
import dataclasses
import enum
import functools
import hashlib
import importlib
import json
import math
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import types
from collections.abc import Callable
from fractions import Fraction

import numpy as np

from econostockes.economy import Economy, EconomyConfig
from econostockes.graph import build_graph
from econostockes.policy import MIXED_ECONOMY_POLICY, PolicyConfig
from econostockes.shocks import place_pattern
from econostockes.system import SYSTEMS, SystemConfig
from econostockes import transport as tr
from experiments.money import capital_a, credit_causes, money_smoke, owner_credit, public_finance
from experiments.money import several_banks, survival_a, survival_b
from experiments.transport import transport_c as tc

ROOT = pathlib.Path(__file__).resolve().parent.parent
FINGERPRINTS = ROOT / "tests" / "golden" / "fingerprints.json"
GOLDEN = ROOT / "results" / "golden"          # git-ignored: the tag's outputs, computed once

# NaN, in a float or a float array, is hashed as this value (as in tests/money/fingerprint_util.py).
NAN_VALUE = -1.2345e300
NAN_TOKEN = b"nan"


# ----- the walk ----------------------------------------------------------------------------------

def _qualname(t: type) -> str:
    return f"{t.__module__}.{t.__qualname__}"


def _key_repr(key: object) -> str:
    """The repr a dict key or set element is sorted by; one that shows an address sorts by it."""
    text = repr(key)
    if " at 0x" in text or " object at " in text:
        raise TypeError(f"a key or element of type {type(key).__qualname__} has no canonical "
                        f"order: its repr shows an address ({text})")
    return text


class _Walk:
    """One canonical walk, fed into `h`. Every token is a tag and a length-prefixed payload."""

    def __init__(self, h):
        self.h = h
        self.seen: dict[int, int] = {}     # id of an object on the walk -> its position
        self.keep: list = []               # holds what is on the walk, so no id is reused

    def put(self, tag: str, payload: bytes = b"") -> None:
        self.h.update(tag.encode() + b"\0" + len(payload).to_bytes(8, "little") + payload)

    def first_visit(self, obj: object) -> bool:
        """True the first time `obj` is met; later, hash its position and return False."""
        position = self.seen.get(id(obj))
        if position is not None:
            self.put("ref", str(position).encode())
            return False
        self.seen[id(obj)] = len(self.keep)
        self.keep.append(obj)
        return True

    def array(self, a: np.ndarray) -> None:
        self.put("ndarray", f"{a.dtype.str}|{a.shape}".encode())
        if a.dtype.fields is not None:
            for name in a.dtype.names:
                self.put("field", name.encode())
                self.array(a[name])
        elif a.dtype.kind == "O":
            for item in a.ravel(order="C").tolist():
                self.walk(item)
        else:
            if a.dtype.kind in "fc":
                a = np.where(np.isnan(a), NAN_VALUE, a).astype(a.dtype, copy=False)
            self.put("bytes", np.ascontiguousarray(a).tobytes())

    def mapping(self, items) -> None:
        pairs = sorted(items, key=lambda kv: _key_repr(kv[0]))
        self.put("len", str(len(pairs)).encode())
        for key, value in pairs:
            self.walk(key)
            self.walk(value)

    def sequence(self, items) -> None:
        items = list(items)
        self.put("len", str(len(items)).encode())
        for item in items:
            self.walk(item)

    def attributes(self, obj: object) -> None:
        """An object's `__dict__` (sorted by name) and its `__slots__` (in class order)."""
        held = getattr(obj, "__dict__", None)
        slots = [s for t in type(obj).__mro__ for s in getattr(t, "__slots__", ())
                 if s not in ("__dict__", "__weakref__")]
        if held is None and not slots:
            raise TypeError(f"{_qualname(type(obj))} has no __dict__ or __slots__: the walk "
                            f"cannot reach its state without its address")
        if held is not None:
            self.put("dict")
            self.mapping(held.items())
        for slot in slots:
            self.put("slot", slot.encode())
            try:
                value = getattr(obj, slot)
            except AttributeError:
                self.put("unset")
            else:
                self.walk(value)

    def walk(self, obj: object) -> None:
        t = type(obj)
        # scalars: type name and repr
        if obj is None or t in (bool, int, str):
            self.put(t.__name__, repr(obj).encode())
            return
        if t is float:
            self.put("float", NAN_TOKEN if math.isnan(obj) else repr(obj).encode())
            return
        if t is bytes:
            self.put("bytes", obj)
            return
        if isinstance(obj, enum.Enum):
            self.put("enum", f"{_qualname(t)}.{obj.name}".encode())
            return
        if isinstance(obj, np.generic):
            self.put("npscalar", t.__name__.encode())
            self.array(np.asarray(obj))
            return
        if t is Fraction:
            self.put("Fraction", f"{obj.numerator}/{obj.denominator}".encode())
            return
        if t in (range, slice):
            self.put(t.__name__, repr(obj).encode())
            return
        if isinstance(obj, type):
            self.put("type", _qualname(obj).encode())
            return
        if isinstance(obj, (types.FunctionType, types.BuiltinFunctionType)):
            self_ = getattr(obj, "__self__", None)
            if isinstance(obj, types.BuiltinFunctionType) and not (
                    self_ is None or isinstance(self_, types.ModuleType)):
                raise TypeError(f"bound builtin {obj!r}: the walk cannot reach its owner")
            self.put("function", f"{obj.__module__}.{obj.__qualname__}".encode())
            if isinstance(obj, types.FunctionType):
                self.put("defaults")
                self.walk(obj.__defaults__)
                self.walk(obj.__kwdefaults__)
                self.put("closure")
                self.sequence(c.cell_contents for c in obj.__closure__ or ())
            return
        if isinstance(obj, tuple) and not hasattr(obj, "__dict__"):
            # tuples (and named tuples) are values: hashed by content, not position
            self.put("tuple", _qualname(t).encode())
            self.sequence(obj)
            return
        if isinstance(obj, frozenset):
            self.put("frozenset", _qualname(t).encode())
            self.sequence(sorted(obj, key=_key_repr))
            return
        # everything else can be met twice: by position after the first time
        if not self.first_visit(obj):
            return
        if isinstance(obj, np.ndarray):
            self.array(obj)
        elif isinstance(obj, np.random.Generator):
            self.put("Generator")
            self.walk(obj.bit_generator.state)
        elif isinstance(obj, np.random.BitGenerator):
            self.put("BitGenerator", _qualname(t).encode())
            self.walk(obj.state)
        elif isinstance(obj, types.MethodType):
            self.put("method", obj.__func__.__qualname__.encode())
            self.walk(obj.__func__)
            self.walk(obj.__self__)
        elif isinstance(obj, functools.partial):
            self.put("partial")
            self.walk(obj.func)
            self.walk(obj.args)
            self.walk(obj.keywords)
        elif isinstance(obj, dict):
            self.put("mapping", _qualname(t).encode())
            if isinstance(obj, collections.defaultdict):
                self.walk(obj.default_factory)
            self.mapping(obj.items())
            if hasattr(obj, "__dict__"):
                self.attributes(obj)
        elif isinstance(obj, (list, collections.deque)):
            self.put("sequence", _qualname(t).encode())
            if isinstance(obj, collections.deque):
                self.walk(obj.maxlen)
            self.sequence(obj)
            if hasattr(obj, "__dict__"):
                self.attributes(obj)
        elif isinstance(obj, set):
            self.put("set", _qualname(t).encode())
            self.sequence(sorted(obj, key=_key_repr))
        elif isinstance(obj, tuple):
            self.put("tuple", _qualname(t).encode())
            self.sequence(obj)
            self.attributes(obj)
        else:
            if t.__module__ == "builtins" or isinstance(obj, types.ModuleType):
                raise TypeError(f"the walk cannot reach a {_qualname(t)} without its address")
            self.put("object", _qualname(t).encode())
            self.attributes(obj)


def state_digest(obj: object) -> str:
    """sha256 hex of `obj`'s whole state, by a canonical walk (see the module docstring)."""
    h = hashlib.sha256()
    _Walk(h).walk(obj)
    return h.hexdigest()


# ----- the cases ---------------------------------------------------------------------------------

SEED = 0
QUICK = {"n_agents": 300, "n_nodes": 4}          # the experiments' quick size (money_smoke.QUICK)
# Stage 2b's levers all on (tests/money/test_causal_checks.py STAGE_2B_POLICY): two-band income tax,
# wealth tax with exemption, welfare to the unemployed, deaths, estate tax.
STAGE_2B_POLICY = PolicyConfig(income_tax_rate=0.1, income_tax_high_rate=0.4,
                               income_tax_threshold=80, wealth_tax_rate=0.02,
                               wealth_tax_exemption=100, welfare_target="unemployed",
                               death_rate=0.01, estate_tax_rate=0.3)
FIRM_TYPES = SystemConfig(firm_type_weights=(0.8, 0.15, 0.05))   # test_causal_checks.FIRM_TYPES
# Transport: a ring of 16 markets of 20 agents (the stages' quick size per market), reach 0.5.
RING = {"n_markets": 16, "agents_per_market": 20}
BURN_IN = 6                                      # transport's and transport C's quick burn-in


def _plain(n_agents: int, k: int, policy=None, system=None, **econ) -> Economy:
    """An economy built as tests/model/test_snapshots.py does: one generator for graph and agents
    (a random graph of `k` nodes; Wright mode's one empty node when `k` is 1)."""
    rng = np.random.default_rng(SEED)
    graph = build_graph(k, "empty" if k == 1 else "random", rng)
    return Economy(EconomyConfig(n_agents=n_agents, **econ), graph, rng, policy, system)


def _money(arm: str, **kw) -> Economy:
    return money_smoke._build(SEED, QUICK, money_smoke.arm_config(arm, **kw))


def _credit(arm: str, money_changes: dict | None = None) -> Economy:
    econ, money = credit_causes.arm_config(arm)
    if money_changes:
        money = dataclasses.replace(money, **money_changes)
    return credit_causes._build(SEED, QUICK, econ, money)


def _banks(arm: str, money_changes: dict | None = None, **banking_changes) -> Economy:
    econ, money, banking = several_banks.arm_config(arm)
    if money_changes:
        money = dataclasses.replace(money, **money_changes)
    banking = dataclasses.replace(banking, **banking_changes)
    return several_banks._build(SEED, QUICK, econ, money, banking)


def _capital(arm: str) -> Economy:
    return capital_a._build(SEED, QUICK, *capital_a.arm_config(arm))


def _survival(config: tuple, policy: PolicyConfig = MIXED_ECONOMY_POLICY) -> Economy:
    """`survival_a._build` (shared by survival A and B, public finance and owner credit)."""
    return survival_a._build(SEED, QUICK, *config, policy=policy)


def _transport(price_sensitivity: float, mobility: float = 0.05, record_spenders: bool = False,
               reach: float = 0.5) -> Economy:
    """A ring of `RING` markets as the transport stages build it (graph and generator keys of
    `transport_c._Run`: the returns experiment, its default row, seed index 0)."""
    k = RING["n_markets"]
    graph = tc._graph(SEED, "ring", k, 0)
    rng = np.random.default_rng([SEED, tc.EXPERIMENTS.index("returns") + 1,
                                 tc.RETURNS_SETTINGS.index((0.2, 16, 0.5, 0.05)), 0])
    config = EconomyConfig(n_agents=k * RING["agents_per_market"],
                           price_sensitivity=price_sensitivity, mobility=mobility,
                           reach=reach, record_spenders=record_spenders)
    return Economy(config, graph, rng)


def _founders_pilot() -> Economy:
    """Stage 4d's pilot: stage 4c's default returns row (delta 0.2, L 16, s 0.5, mobility 0.05,
    spenders recorded) with `founder_mobility` 0, so no founder field reaches the config."""
    return _transport(0.5, mobility=0.05, record_spenders=True)


def _dial(k: int) -> np.ndarray:
    """Transport C's dial at its default row: A_i = 1 + 0.2 cos(2 pi i / 16)."""
    return 1.0 + 0.2 * tr.cosine_pattern(np.arange(k), 16)


def _transport_hold() -> Economy:
    """Transport's held pattern (length 8, size 0.3, s 0.5) on an economy whose market
    productivity is set from the start (A_i = 1 + 0.1 cos(2 pi i / 4))."""
    e = _transport(0.5)
    e.set_market_productivity(1.0 + 0.1 * tr.cosine_pattern(np.arange(RING["n_markets"]), 4))
    return e


CASES: dict[str, Callable[[], Economy]] = {
    # Wright revenue: the value pool V (one node)
    "wright": lambda: _plain(400, 1, revenue_rule="wright"),
    # output revenue at the defaults (the closed economy of stage 2)
    "output_defaults": lambda: _plain(500, 6),
    # stage 2b: income (two bands), wealth and estate tax, welfare, deaths
    "policies_2b": lambda: _plain(500, 6, STAGE_2B_POLICY),
    "welfare_all": lambda: _plain(400, 5, PolicyConfig(income_tax_rate=0.2, welfare_target="all")),
    # co-op and state systems
    "systems_coop_ward": lambda: _plain(400, 5, MIXED_ECONOMY_POLICY,
                                        _system("cooperative", coop_admission="ward")),
    "systems_state": lambda: _plain(400, 5, MIXED_ECONOMY_POLICY, SYSTEMS["state"]),
    "systems_mixed_types_monopoly": lambda: _plain(
        400, 5, STAGE_2B_POLICY,
        dataclasses.replace(FIRM_TYPES, hire_rule="marginal_revenue", scale_exponent=1.2)),
    # the money rungs: issuance (rate, path), the state bank under a fixed rate
    "money_issuance_rate": lambda: _money("issuance_rate"),
    "money_pulse_treasury": lambda: _pulse_treasury(),
    "money_state_bank_fixed": lambda: money_smoke._build(SEED, QUICK, dataclasses.replace(
        money_smoke.arm_config("state_bank"), policy_rate_rule="fixed")),
    # the credit rungs: the Wright switches, the top rung, the recapitalise dial
    "credit_both_wright": lambda: _credit("both_wright"),
    "credit_rung7": lambda: _credit("rung7"),
    "credit_recapitalise_7": lambda: _credit("dial_recapitalise_7"),
    # one bank failing twice, each resolved by a bail-in that cancels investor-held shares (as
    # test_causal_checks.test_failures_resolve_by_bail_in, at seed 0: rung 0 with thin equity)
    "bank_failure_bail_in": lambda: _credit("rung0", {"bank_equity_init": 0.001}),
    # several banks with failures: layer 2 (five banks, mixed footprints, bank choice, deposit
    # rates), bail-ins of own creditors; layer 1 (ten national banks, clearing), the deposit
    # guarantee scheme paying in, flat premiums
    "banks_layer2_failure": lambda: _banks("layer2_banks5", {"bank_equity_init": 0.001}),
    "banks_layer1_dgs_flat": lambda: _banks("layer1", {"bank_equity_init": 0.001},
                                            dgs_premium_basis="flat"),
    # capital (capital A: exit, capital, steady production)
    "capital_steady": lambda: _capital("capital_steady"),
    # survival plan A: the wage layer with v/u, rent sharing, books with the guarantee
    "survival_a_wages_vu_rent": lambda: _survival(_replace_survival(
        survival_a.arm_config("wages_vu"), rent_sharing=True)),
    "survival_a_books_guarantee": lambda: _survival(survival_a.arm_config("books_guarantee")),
    # survival plan B: owners, types, learning, customers, occupational founding
    "survival_b_founding": lambda: _survival(survival_b.arm_config("founding")),
    "survival_b_learning_no_owner": lambda: _survival(survival_b.arm_config("learning_no_owner")),
    # public finance (UI, assistance, the public employer) on plan B's full arm
    "public_finance": lambda: _survival(*_split_policy(public_finance.arm_config("founding_pf"))),
    # owner credit: legal form, guarantee, self-employed underwriting, recapitalising bail-in
    # (thin starting equity, so that banks fail and the bail-in recapitalises)
    "owner_credit": lambda: _survival(*_split_policy(_thin_equity(
        owner_credit.arm_config("founding_pf_legal_uw_recap")))),
    # transport: a held pattern with market productivity; a demand boost
    "transport_hold": _transport_hold,
    "demand_boost": lambda: _transport(0.5),
    # the founders pilot (stage 4c's returns row, founder_mobility 0), its dial set after burn-in
    "founders_pilot": _founders_pilot,
}


def _system(name: str, **changes) -> SystemConfig:
    return dataclasses.replace(SYSTEMS[name], **changes)


def _pulse_treasury() -> Economy:
    """Money smoke's pulse arm (an issuance path: 10% of the money at month 12), to the
    treasury."""
    money = money_smoke.arm_config("pulse", pulse_month=12, m0=QUICK["n_agents"] * 100)
    return money_smoke._build(SEED, QUICK, dataclasses.replace(money, issuance_target="treasury"))


def _replace_survival(config: tuple, **changes) -> tuple:
    *head, survival = config
    return (*head, dataclasses.replace(survival, **changes))


def _thin_equity(config: tuple) -> tuple:
    econ, money, *rest = config
    return (econ, dataclasses.replace(money, bank_equity_init=0.001), *rest)


def _split_policy(config: tuple) -> tuple:
    """(economy keywords, money, banking, capital, survival, policy) -> (the first five, policy)."""
    return config[:5], config[5]


def _hold(e: Economy, month: int) -> None:
    """Transport's held pattern: placed before each of the 12 months after the burn-in."""
    if BURN_IN <= month < BURN_IN + 12:
        place_pattern(e, tr.cosine_pattern(np.arange(RING["n_markets"]), 8), 0.3)


def _boost(e: Economy, month: int) -> None:
    """A demand boost of 2 at market 0 for months 6 to 17 (`shocks.step_schedule`)."""
    boost = np.ones(RING["n_markets"])
    if 6 <= month < 18:
        boost[0] = 2.0
    e.set_demand_boost(boost)


def _dial_on(e: Economy, month: int) -> None:
    """Transport C's dial, switched on before the first month after the burn-in."""
    if month == BURN_IN:
        e.set_market_productivity(_dial(RING["n_markets"]))


# Interventions some cases make before a month (0-based), as their experiments do.
BEFORE_MONTH: dict[str, Callable[[Economy, int], None]] = {
    "transport_hold": _hold,
    "demand_boost": _boost,
    "founders_pilot": _dial_on,
}


def run_digests(name: str, months: int) -> list[str]:
    """Build case `name`, step it `months` times; after each month feed the digests of the
    economy and of the month's record into one running sha256 and keep its hex digest."""
    economy = CASES[name]()
    before = BEFORE_MONTH.get(name)
    h = hashlib.sha256()
    out = []
    for month in range(months):
        if before is not None:
            before(economy, month)
        record = economy.step_month()
        h.update(bytes.fromhex(state_digest(economy)))
        h.update(bytes.fromhex(state_digest(record)))
        out.append(h.hexdigest())
    return out


MONTHS = 36                                     # per case; the whole file checks in about 30 s


def _record() -> dict[str, list[str]]:
    return {name: run_digests(name, MONTHS) for name in CASES}


# ----- experiment outputs and trace printouts ----------------------------------------------------

QUICK_RUN = ["--quick", "--workers", "2"]
_Q = QUICK_RUN
# In the README's order (section "Experiments and results"), each command with the arguments
# the quick run takes. `--out` is added by the runner. Baselines, closed economy, flow
# measurement and money smoke have no `--workers`. `founders` runs its pilot only, as the README.
EXPERIMENTS: list[tuple[str, list[str]]] = [
    ("experiments.wealth.baselines", ["--quick"]),
    ("experiments.economy.closed_economy", ["--quick"]),
    ("experiments.transport.flow_measurement", ["--quick"]),
    ("experiments.economy.policies", _Q),
    ("experiments.economy.regimes", _Q),
    ("experiments.economy.calibrate_mixed", _Q),
    ("experiments.economy.systems", _Q),
    ("experiments.economy.policy_search", _Q),
    ("experiments.money.credit_causes", _Q),
    ("experiments.money.bank_calibration", ["cover", *_Q]),
    ("experiments.money.bank_calibration", ["switch", *_Q]),
    ("experiments.money.several_banks", _Q),
    ("experiments.money.capital_a", _Q),
    ("experiments.money.capital_a_diagnostics", _Q),
    ("experiments.money.survival_a", _Q),
    ("experiments.money.survival_a_diagnostics", _Q),
    ("experiments.money.survival_b", _Q),
    ("experiments.money.public_finance", _Q),
    ("experiments.money.owner_credit", _Q),
    ("experiments.transport.transport", _Q),
    ("experiments.transport.transport_age", _Q),
    ("experiments.transport.transport_c", _Q),
    ("experiments.transport.founders", ["--only", "pilot", *_Q]),
    ("experiments.money.money_smoke", ["--quick"]),
]

# The trace scripts, with the arguments that read the full JSONs in results/ (the results
# documents 12 to 17). `trace_transport` needs `transport.json` and `transport_timing.json`, which
# results/ does not hold (the full run's `transport.json` was not kept): it reads the quick
# output of the `experiments.transport.transport` command above, so `experiments record` comes first.
# That trace asserts the file is not a quick run, so it stops at its header with exit 1: what is
# recorded is that refusal (its stdout and exit code), a weak check, not the document's numbers.
_TRANSPORT_QUICK = "results/golden/experiments/transport/transport.json"
TRACES: list[tuple[str, list[str]]] = [
    ("experiments.money.trace_survival_b", ["results/survival_b.json"]),
    ("experiments.money.trace_public_finance", ["results/public_finance.json",
                                                "results/survival_b.json",
                                                "results/owner_credit.json"]),
    ("experiments.money.trace_owner_credit", ["results/owner_credit.json",
                                              "results/public_finance.json",
                                              "results/survival_b.json"]),
    ("experiments.transport.trace_transport", [_TRANSPORT_QUICK]),
    ("experiments.transport.trace_transport_c", ["results/transport_c.json"]),
    ("experiments.transport.trace_founders", ["--require-4c", "results/founders.json",
                                              "results/transport_c.json"]),
]

# Keys dropped (at any depth) before two outputs are compared: wall time only. The worker count
# is not dropped: every run uses `--workers 2`, so it is equal on both sides, and a key
# called `workers` also holds a class count in the outputs of closed economy, systems and
# survival A diagnostics, which must stay compared.
IGNORED_KEYS = frozenset({
    "wall_time_s",      # wall time of the run: credit_causes, capital_a, capital_a_diagnostics,
                        # survival_a, survival_a_diagnostics, survival_b, public_finance,
                        # owner_credit, several_banks
    "run_seconds",      # seconds per run, keyed "arm/seed": same ten outputs as wall_time_s
    "wall_seconds",     # wall time: calibrate_mixed, founders, and the timing files of
                        # policy_search, regimes, systems, transport_c (and transport's)
    "seconds",          # seconds of one run or phase: policies (settings.runs[]) and the timing
                        # files of policy_search, regimes, systems, transport, transport_c
    "seconds_by_seed",  # founders (pilot): seconds of each seed's run
})


def strip(obj):
    """`obj` with the keys of `IGNORED_KEYS` dropped from every dict at any depth."""
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in obj.items() if k not in IGNORED_KEYS}
    if isinstance(obj, list):
        return [strip(v) for v in obj]
    return obj


def first_difference(a, b, path: str = "") -> str | None:
    """The path of the first difference between two JSON values (NaN equals NaN), or None."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key in a.keys() | b.keys():
            if key not in a or key not in b:
                return f"{path}/{key} (in {'the record' if key in b else 'the new run'} only)"
        for key in a:
            found = first_difference(a[key], b[key], f"{path}/{key}")
            if found:
                return found
        return None
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path} (length {len(a)} against {len(b)})"
        for i, (x, y) in enumerate(zip(a, b)):
            found = first_difference(x, y, f"{path}[{i}]")
            if found:
                return found
        return None
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return None
    if type(a) is not type(b) or a != b:
        return f"{path} ({json.dumps(a)[:60]} against {json.dumps(b)[:60]})"
    return None


def parse_map(items: list[str]) -> dict[str, str]:
    """`--map OLD=NEW` items as a dict. Raises `ValueError` naming the item when it is not
    `OLD=NEW`, when OLD is not a module of `EXPERIMENTS` or `TRACES` (a typo would otherwise run
    the old module and pass vacuously), or when NEW cannot be imported."""
    known = {module for module, _ in EXPERIMENTS + TRACES}
    mapping = {}
    for item in items:
        old, sep, new = item.partition("=")
        if not sep or not old or not new:
            raise ValueError(f"--map {item!r}: expected OLD=NEW")
        if old not in known:
            raise ValueError(f"--map {item!r}: {old!r} is not a module of EXPERIMENTS or TRACES")
        try:
            importlib.import_module(new)
        except ImportError as error:
            raise ValueError(f"--map {item!r}: {new!r} cannot be imported ({error})") from error
        mapping[old] = new
    return mapping


def experiment_name(module: str, args: list[str]) -> str:
    """The folder name of a command: its module, and its leading word if it has one."""
    name = module.rsplit(".", 1)[-1]
    return f"{name}_{args[0]}" if args and not args[0].startswith("-") else name


def _run(module: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", module, *args], cwd=ROOT, text=True,
                          capture_output=True)


def _json_files(folder: pathlib.Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(folder.glob("*.json"))}


def run_experiments(work: pathlib.Path, keep: pathlib.Path | None,
                    mapping: dict[str, str]) -> dict[str, dict[str, object]] | None:
    """Run `EXPERIMENTS` in order into `work`; return, per command name, the JSON files it wrote
    or rewrote (parsed), or None after printing what failed. With `keep`, also write them there."""
    out: dict[str, dict[str, object]] = {}
    for module, args in EXPERIMENTS:
        name = experiment_name(module, args)
        before = _json_files(work)
        started = time.perf_counter()
        done = _run(mapping.get(module, module), [*args, "--out", str(work)])
        seconds = time.perf_counter() - started
        if done.returncode:
            print(f"{name}: exit {done.returncode} after {seconds:.0f} s\n{done.stderr[-2000:]}")
            return None
        after = _json_files(work)
        files = {f: json.loads(b) for f, b in after.items() if before.get(f) != b}
        print(f"{name}: {', '.join(files) or 'no file'} in {seconds:.0f} s", flush=True)
        out[name] = files
        if keep is not None:
            (keep / name).mkdir(parents=True, exist_ok=True)
            for f in files:
                (keep / name / f).write_bytes(after[f])
    return out


def _missing_record(keep: pathlib.Path, names: list[str], pattern: str) -> bool:
    """Say so and return True when the record folder holds nothing for one of `names`."""
    gone = [n for n in names if not list(keep.glob(pattern.format(n)))]
    if gone:
        print(f"no golden record in {keep} for {len(gone)} of {len(names)} commands "
              f"(first: {gone[0]}); run `python -m tools.golden {keep.name} record` "
              f"on the code to compare against first, then `check` after the change")
    return bool(gone)


def experiments(action: str, mapping: dict[str, str]) -> int:
    keep = GOLDEN / "experiments"
    if action == "check" and _missing_record(
            keep, [experiment_name(m, a) for m, a in EXPERIMENTS], "{}/*.json"):
        return 1
    if action == "record":
        shutil.rmtree(keep, ignore_errors=True)
        with tempfile.TemporaryDirectory() as work:
            ran = run_experiments(pathlib.Path(work), keep, {})
        return 0 if ran is not None else 1
    with tempfile.TemporaryDirectory() as work:
        ran = run_experiments(pathlib.Path(work), None, mapping)
    if ran is None:
        return 1
    failed = 0
    for module, args in EXPERIMENTS:
        name = experiment_name(module, args)
        recorded = {p.name: json.loads(p.read_text()) for p in sorted((keep / name).glob("*.json"))}
        if set(recorded) != set(ran[name]):
            print(f"{name}: wrote {sorted(ran[name])}, the record holds {sorted(recorded)}")
            failed += 1
            continue
        for f in recorded:
            found = first_difference(strip(ran[name][f]), strip(recorded[f]))
            if found:
                print(f"{name}: {f} differs at {found}")
                failed += 1
    print(f"{len(EXPERIMENTS) - failed} of {len(EXPERIMENTS)} commands equal")
    return 1 if failed else 0


def traces(action: str, mapping: dict[str, str]) -> int:
    keep = GOLDEN / "traces"
    if action == "check" and _missing_record(
            keep, [m.rsplit(".", 1)[-1] for m, _ in TRACES], "{}.json"):
        return 1
    keep.mkdir(parents=True, exist_ok=True)
    failed = 0
    for module, args in TRACES:
        started = time.perf_counter()
        done = _run(mapping.get(module, module), args)
        got = {"returncode": done.returncode, "stdout": done.stdout}
        path = keep / f"{module.rsplit('.', 1)[-1]}.json"
        if action == "record":
            path.write_text(json.dumps(got, indent=1) + "\n")
            print(f"{module}: exit {done.returncode}, {len(done.stdout.splitlines())} lines "
                  f"in {time.perf_counter() - started:.1f} s")
        elif got != json.loads(path.read_text()):
            recorded = json.loads(path.read_text())
            line = next((i + 1 for i, (x, y) in enumerate(zip(got["stdout"].splitlines(),
                        recorded["stdout"].splitlines())) if x != y), None)
            print(f"{module}: differs (exit {done.returncode} against {recorded['returncode']}, "
                  f"first differing line {line})")
            failed += 1
    if action == "check":
        print(f"{len(TRACES) - failed} of {len(TRACES)} traces equal")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.golden", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="what", required=True)
    fp = sub.add_parser("fingerprints", help="the run fingerprints of CASES")
    fp.add_argument("action", choices=("record", "check"))
    for what, text in (("experiments", "the quick outputs of EXPERIMENTS"),
                       ("traces", "the printouts of TRACES")):
        p = sub.add_parser(what, help=text)
        p.add_argument("action", choices=("record", "check"))
        p.add_argument("--map", action="append", default=[], metavar="OLD=NEW",
                       help="in a check, run module OLD as NEW (the record keeps OLD's name)")
    args = parser.parse_args(argv)
    if args.what != "fingerprints":
        try:
            mapping = parse_map(args.map)
        except ValueError as error:
            parser.error(str(error))                # exits with status 2
        return (experiments if args.what == "experiments" else traces)(args.action, mapping)
    started = time.perf_counter()
    if args.action == "record":
        digests = _record()
        FINGERPRINTS.parent.mkdir(parents=True, exist_ok=True)
        FINGERPRINTS.write_text(json.dumps(digests, indent=1) + "\n")
        print(f"recorded {len(digests)} cases into {FINGERPRINTS.relative_to(ROOT)} "
              f"in {time.perf_counter() - started:.1f} s")
        return 0
    recorded = json.loads(FINGERPRINTS.read_text())
    failed = sorted(set(CASES) ^ set(recorded))
    for name in failed:
        print(f"{name}: in {'CASES' if name in CASES else 'the file'} only")
    for name in sorted(set(CASES) & set(recorded)):
        got = run_digests(name, len(recorded[name]))
        if got != recorded[name]:
            month = next(i for i, (a, b) in enumerate(zip(got, recorded[name])) if a != b)
            print(f"{name}: differs from month {month + 1}")
            failed.append(name)
    print(f"{len(recorded) - len(failed)} of {len(recorded)} cases equal "
          f"in {time.perf_counter() - started:.1f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
