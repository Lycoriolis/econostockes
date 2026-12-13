"""Agent economy of capitalists, workers and unemployed on a graph of market nodes.

`Economy` holds the state of one run and advances it a month at a time (`step_month`). The rules
of the model, with the paper's labels, are written out in docs/model.md. Its methods live in
the parts below: `Economy` inherits from one mixin per part, all of them share one set of
instance attributes, set up by `Economy.__init__` through each mixin's `_init_*` methods, and no
method name may be defined twice (tests/model/test_economy_mixins.py).
- `economy.py`: `EconomyConfig`, `Economy.__init__`, `step_month` and the activation.
- `_economy_firms.py`: firm endings (closure, books, claims) and the small firm queries.
- `_economy_policy.py`: profit and wealth taxes, death and inheritance, pooled welfare.
- `_economy_systems.py`: co-ops, the state firm, productivity by firm type, the founding type.
- `_economy_labour.py`: hiring, firing, separations, wages and payroll, migration.
- `_economy_market.py`: spending, production, goods-market clearing and prices.
- `_economy_survival.py`: firm survival, vacancies, wage search, founding, books, learning.
- `_economy_credit.py`: money creation, firm and household credit, underwriting, policy rate.
- `_economy_banking.py`: bank books, choice, pricing, deposit rates, DGS, resolution, settlement.
- `_economy_capital.py`: capital stock, depreciation, used-capital lots and investment.
- `_economy_public.py`: public finance: UI, assistance, the public employer, purchases.
- `_economy_record.py`: the monthly record builders (`MonthRecord` and its sub-records).
- `_economy_constants.py`: constants shared by the modules above.
"""


import math
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from econostockes._economy_banking import _BankingMixin
from econostockes._economy_capital import _CapitalMixin
from econostockes._economy_constants import (
    POOL_TERMS,
    REVENUE_RULES,
    SEPARATION_KINDS,  # noqa: F401
    UI_KINDS,  # noqa: F401
    _AGENT_ACCOUNT,  # noqa: F401
    _N_FLOW_TYPES,
    _REACH_MAX_DENOMINATOR,
)
# Re-exported: these constants lived in this module before the split into mixins, and code
# outside it imports them from here (e.g. tests/money/test_survival_books.py, `_COOP_ACCOUNT`).
from econostockes._economy_constants import (  # noqa: F401
    _CASH_IN,
    _CASH_OUT,
    _CLASS_HAZARD_MONTHS,
    _COOP_ACCOUNT,
    _DISTRESS_CAUSES,
    _NO_LIMIT,
    _PAYOUT_HISTORY_MONTHS,
    _YOUNG_FIRM_MONTHS,
)
from econostockes._economy_credit import _CreditMixin
from econostockes._economy_firms import _FirmsMixin
from econostockes._economy_labour import _LabourMixin
from econostockes._economy_market import _MarketMixin
from econostockes._economy_policy import _PolicyMixin
from econostockes._economy_public import _PublicFinanceMixin
from econostockes._economy_record import _RecordMixin
from econostockes._economy_survival import _SurvivalMixin
from econostockes._economy_systems import _SystemsMixin
from econostockes.bank import pro_rata_cuts  # noqa: F401
from econostockes.banking import BankingConfig
from econostockes.capital import CapitalConfig
from econostockes.firm_learning import appeal, weighted_shares  # noqa: F401
from econostockes.graph import Graph
from econostockes.market import clear_market  # noqa: F401
from econostockes.money import MoneyConfig, _exact_fraction
from econostockes.policy import (
    ESTATE_TAX,  # noqa: F401
    N_TAXES,
    PROFIT_TAX,  # noqa: F401
    WAGE_TAX,  # noqa: F401
    WEALTH_TAX,  # noqa: F401
    PolicyConfig,
    estate_tax,  # noqa: F401
    income_tax,  # noqa: F401
    wealth_tax,  # noqa: F401
    welfare_share,  # noqa: F401
)
from econostockes.public_finance import ui_benefit  # noqa: F401
from econostockes.record import (
    CAPITALISTS,  # noqa: F401
    MIGRATION,  # noqa: F401
    SPENDING,  # noqa: F401
    UNEMPLOYED,  # noqa: F401
    WAGES,  # noqa: F401
    WORKERS,  # noqa: F401
    MonthRecord,
)
from econostockes.survival import SurvivalConfig
from econostockes.system import (
    CAPITALIST,  # noqa: F401
    COOPERATIVE,
    NO_FIRM,
    PUBLIC,  # noqa: F401
    STATE,
    SystemConfig,
    output_units,  # noqa: F401
)
from econostockes.window import Trailing, ring_sum  # noqa: F401


def _require_int(name: str, value: object, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


@dataclass(frozen=True)
class EconomyConfig:
    """Parameters of an economy. Invalid values raise ValueError naming the field."""

    n_agents: int = 2000
    money_per_agent: int = 100
    wage_min: int = 10
    wage_max: int = 90
    revenue_rule: str = "output"
    reach: float = 0.5
    mobility: float = 0.05
    price_sensitivity: float = 0.5
    monthly_payroll: bool = False
    owner_keeps_payroll: bool = False
    # Per-market productivity factor A_i (one per node), multiplying the firm type's
    # productivity where output is made; None is off. Factor 1.0 keeps the integer path.
    market_productivity: tuple[float, ...] | None = None
    # Record, per month and node, the coins that cleared and the Herfindahl index of the
    # spenders there (`MonthRecord.spent`, `spender_hhi`); off records nothing.
    record_spenders: bool = False

    def __post_init__(self) -> None:
        for name in ("monthly_payroll", "owner_keeps_payroll"):
            if not isinstance(getattr(self, name), (bool, np.bool_)):
                raise ValueError(f"{name} must be a bool, got {getattr(self, name)!r}")
        _require_int("n_agents", self.n_agents, 2)
        _require_int("money_per_agent", self.money_per_agent, 0)
        _require_int("wage_min", self.wage_min, 0)
        _require_int("wage_max", self.wage_max, 1)
        if self.wage_max < self.wage_min:
            raise ValueError(
                f"wage_max must be at least wage_min, got wage_min={self.wage_min}, "
                f"wage_max={self.wage_max}"
            )
        if self.revenue_rule not in REVENUE_RULES:
            raise ValueError(
                f"revenue_rule must be one of {REVENUE_RULES}, got {self.revenue_rule!r}"
            )
        for name in ("reach", "mobility"):
            v = getattr(self, name)
            if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.number)) or not 0.0 <= float(v) <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {v!r}")
        ps = self.price_sensitivity
        if isinstance(ps, (bool, np.bool_)) or not isinstance(ps, (int, float, np.number)) or not 0.0 <= float(ps) < math.inf:
            raise ValueError(
                f"price_sensitivity must be finite and non-negative, got {ps!r}"
            )

    @property
    def average_wage(self) -> float:
        return (self.wage_min + self.wage_max) / 2


def _check_survival(survival: object, config: "EconomyConfig", money_config: object,
                    capital: object) -> None:
    """The survival config's checks against the other configs, each ValueError naming
    `survival`: its type; a non-default one needs revenue_rule "output", `bank_enabled`,
    `monthly_payroll` and `price_response_enabled` (spec section 3); `wage_search` needs
    `smooth_firing` (it reads the firm windows); `firm_books` and `exit_rule="books"` go
    together. A money or capital config of the wrong type is left to its own check."""
    if not isinstance(survival, SurvivalConfig):
        raise ValueError(f"survival must be a SurvivalConfig, got {survival!r}")
    money = MoneyConfig() if money_config is None else money_config
    capital = CapitalConfig() if capital is None else capital
    if not survival.is_default:
        if config.revenue_rule != "output":
            raise ValueError("a non-default survival config needs revenue_rule 'output'")
        if isinstance(money, MoneyConfig) and not money.bank_enabled:
            raise ValueError("a non-default survival config needs bank_enabled")
        if not config.monthly_payroll:
            raise ValueError("a non-default survival config needs monthly_payroll")
        if isinstance(money, MoneyConfig) and not money.price_response_enabled:
            raise ValueError("a non-default survival config needs price_response_enabled")
        if (survival.u_star_rule != "fixed" and isinstance(money, MoneyConfig)
                and money.policy_rate_rule == "fixed"):
            raise ValueError("survival config u_star_rule needs money policy_rate_rule 'taylor' "
                             "(u_star_rule does nothing under a fixed policy_rate_rule)")
    if not isinstance(capital, CapitalConfig):
        return
    if survival.wage_search and not capital.smooth_firing:
        raise ValueError("wage_search in the survival config needs capital smooth_firing")
    if survival.firm_books and capital.exit_rule != "books":
        raise ValueError("firm_books in the survival config needs capital exit_rule 'books'")
    if capital.exit_rule == "books" and not survival.firm_books:
        raise ValueError("capital exit_rule 'books' needs firm_books in the survival config")


class Economy(
    _CapitalMixin,
    _PublicFinanceMixin,
    _SurvivalMixin,
    _CreditMixin,
    _BankingMixin,
    _RecordMixin,
    _FirmsMixin,
    _PolicyMixin,
    _SystemsMixin,
    _LabourMixin,
    _MarketMixin,
):
    """Agents with money, a home node and an employer; advanced one month at a time.

    `money[i]`, `home[i]` and `employer[i]` (-1 for none) describe agent i. `pool` is the
    market value V: money spent and not yet received by firms (Wright mode; always 0 in
    output mode). In output mode, coins spent during the month are held per destination node
    until `step_month` clears the markets at month end, `goods` maps each firm owner to its
    units on sale this month, and `last_price[k]` is node k's most recent price.
    `step_month` runs the activations described in the module docstring and returns a
    `MonthRecord`; `total_money()` counts agents, firm cash, V, the uncleared month spending and the
    treasury. `system`, `firm_type` and `firm_cash` are described in the module docstring.
    """

    def __init__(
        self,
        config: EconomyConfig,
        graph: Graph,
        rng: np.random.Generator,
        policy: PolicyConfig | None = None,
        system: SystemConfig | None = None,
        money_config: MoneyConfig | None = None,
        banking: BankingConfig | None = None,
        capital: CapitalConfig | None = None,
        survival: SurvivalConfig | None = None,
    ):
        # The survival checks run first, so a missing requirement names `survival` (ruling N12).
        survival = SurvivalConfig() if survival is None else survival
        _check_survival(survival, config, money_config, capital)
        policy = PolicyConfig() if policy is None else policy
        if not isinstance(policy, PolicyConfig):
            raise ValueError(f"policy must be a PolicyConfig, got {policy!r}")
        if policy.public_finance and not survival.wage_search:
            # unemployment insurance reads the lost job's posted wage, and the public
            # employer (task 3) hires through the job search (preflight N21)
            raise ValueError("public_finance in the policy needs wage_search in the survival "
                             "config")
        money_config = MoneyConfig() if money_config is None else money_config
        if not isinstance(money_config, MoneyConfig):
            raise ValueError(f"money_config must be a MoneyConfig, got {money_config!r}")
        if not money_config.is_default and config.revenue_rule == "wright":
            raise ValueError("a non-default money_config needs revenue_rule 'output', not 'wright'")
        banking = BankingConfig() if banking is None else banking
        if not isinstance(banking, BankingConfig):
            raise ValueError(f"banking must be a BankingConfig, got {banking!r}")
        if not banking.is_default and not money_config.bank_enabled:
            raise ValueError("a non-default banking config needs bank_enabled")
        if banking.bail_in_amount == "recapitalise" and money_config.bank_failure != "bankrupt":
            raise ValueError("bail_in_amount 'recapitalise' needs bank_failure 'bankrupt'")
        capital = CapitalConfig() if capital is None else capital
        if not isinstance(capital, CapitalConfig):
            raise ValueError(f"capital must be a CapitalConfig, got {capital!r}")
        if not capital.is_default and config.revenue_rule == "wright":
            raise ValueError(
                "a non-default capital config needs revenue_rule 'output', not 'wright'"
            )
        if capital.capital_enabled and not money_config.bank_enabled:
            # The investment return gate reads the loan rate.
            raise ValueError("capital_enabled in the capital config needs bank_enabled")
        system = SystemConfig() if system is None else system
        if not isinstance(system, SystemConfig):
            raise ValueError(f"system must be a SystemConfig, got {system!r}")
        if survival.occupational_founding and not system.all_capitalist:
            # founding as occupational choice founds every firm capitalist (ruling N17)
            raise ValueError("occupational_founding in the survival config needs an "
                             "all-capitalist system (ruling N17)")
        if policy.is_active and config.revenue_rule == "wright":
            raise ValueError("an active policy needs revenue_rule 'output', not 'wright'")
        if not system.is_default and config.revenue_rule == "wright":
            raise ValueError("a non-default system needs revenue_rule 'output', not 'wright'")
        if config.revenue_rule == "wright" and graph.n_nodes != 1:
            raise ValueError(
                f"revenue_rule 'wright' needs a one-node graph, got {graph.n_nodes} nodes"
            )
        self.config = config
        self.policy = policy
        self._base_policy = policy  # the thresholds' base when they are indexed (step 2)
        self.system = system
        self.money_config = money_config
        self.banking = banking
        self.capital = capital
        self.survival = survival
        self._survival_records = survival.records
        # firm books (survival task 8): a capitalist firm's money is its `firm_cash`
        self._books_on = survival.firm_books
        # the working owner (plan B task 2): a capitalist head produces; no staff is solo
        self._owner_on = survival.working_owner
        # Firm events (capital plan A), kept only when the capital config records: the firms
        # that ended this month, each (head, born, month, cause, firm_type).
        self._capital_records = capital.records
        self._exits: list[tuple[int, int, int, str, int]] = []
        self.treasury = 0
        self.graph = graph
        self.rng = rng
        n = config.n_agents
        k = graph.n_nodes
        # Integer hiring weight per (a's node, candidate's node): q at home, p next door.
        reach = Fraction(config.reach).limit_denominator(_REACH_MAX_DENOMINATOR)
        p, q = (reach.numerator, reach.denominator) if len(graph.edges) else (0, 1)
        if n * config.money_per_agent * q >= 2**62:
            raise ValueError(
                f"money_per_agent too large for exact hiring weights: n_agents * "
                f"money_per_agent * {q} must stay below 2**62"
            )
        self._reach_weights = (p, q)  # also the sampling weights of a bank review (layer 2)
        self._hire_weight = np.zeros((k, k), dtype=np.int64)
        for node in range(k):
            self._hire_weight[node, node] = q
            self._hire_weight[node, graph.neighbors[node]] = p
        # Spending destinations of a resident of each node: itself, then its neighbours.
        self._destinations = [
            np.concatenate(([node], graph.neighbors[node])).astype(np.int64)
            for node in range(k)
        ]
        self._reachable = np.zeros((k, k), dtype=bool)
        for node, dests in enumerate(self._destinations):
            self._reachable[node, dests] = True
        self._destination_cdf: list[np.ndarray] = []
        self.money = np.full(n, config.money_per_agent, dtype=np.int64)
        self.home = np.arange(n, dtype=np.int64) % graph.n_nodes
        self.employer = np.full(n, -1, dtype=np.int64)
        # Deaths in each slot so far: the heir in slot i is generation[i].
        self.generation = np.zeros(n, dtype=np.int64)
        self._deaths = 0
        self._staff: list[list[int]] = [[] for _ in range(n)]
        self._firm_owner = np.zeros(n, dtype=bool)  # has employees
        # Per head: the firm's type (NO_FIRM for an agent without staff) and the firm's own cash.
        self.firm_type = np.full(n, NO_FIRM, dtype=np.int64)
        self.firm_cash = np.zeros(n, dtype=np.int64)
        self._type_cdf = np.cumsum(system.firm_type_weights)
        # Co-op rules run only when co-ops can exist. Per co-op head: this month's revenue, last
        # month's distribution per member, and consecutive months below the income floor.
        self._coops_on = system.firm_type_weights[COOPERATIVE] > 0
        self._coop_revenue = np.zeros(n, dtype=np.int64)
        self._coop_last_share = np.zeros(n, dtype=np.int64)
        self._coop_bad_months = np.zeros(n, dtype=np.int64)
        retention = _exact_fraction(system.coop_retention_rate)
        self._coop_retention = (retention.numerator, retention.denominator)
        # The floor in whole coins a member: a whole share is below the floor exactly when it
        # is below this.
        self._coop_floor = math.ceil(
            _exact_fraction(system.coop_income_floor)
            * Fraction(config.wage_min + config.wage_max, 2)
        )
        # State rules run only when state firms can exist. Per state head, this month: revenue
        # paid into firm cash, wages paid from it, and the bailout (0 not drawn yet, 1 granted
        # and no coin paid yet, 2 granted and some coins paid, -1 refused, or granted when the
        # treasury had nothing). The fixed state wage and the overstaffing factor, exactly.
        self._state_on = system.firm_type_weights[STATE] > 0
        self._state_revenue = np.zeros(n, dtype=np.int64)
        self._state_wages = np.zeros(n, dtype=np.int64)
        self._bailout = np.zeros(n, dtype=np.int64)
        self._state_wage = round((1 + system.state_wage_premium) * config.average_wage)
        if self._state_on and self._state_wage < 1:
            raise ValueError(
                f"state_wage_premium and the wages give a state wage of {self._state_wage} "
                f"coins; state firms need at least 1"
            )
        excess = 1 + _exact_fraction(system.excess_employment)
        self._state_staffing = (excess.numerator, excess.denominator)
        payout = _exact_fraction(system.state_payout_rate)
        self._state_payout = (payout.numerator, payout.denominator)
        # Revenue each state head received at last month's clearing (hiring is limited by it),
        # and the share of all money the treasury keeps back from welfare.
        self.state_revenue_last = np.zeros(n, dtype=np.int64)
        reserve = _exact_fraction(system.state_reserve_share)
        self._state_reserve = (reserve.numerator, reserve.denominator)
        self._coop_quit_rate = system.coop_quit_rate
        self.pool = 0
        self.month = 0
        # Twice the average wage, so "m > <w>" and "floor(m / <w>)" stay integer.
        self._two_avg_wage = config.wage_min + config.wage_max
        # <w> for the marginal-revenue test; with the price response it is scaled by the mean
        # wage index at step 6, as are `_two_avg_wage`, `_state_wage` and `_coop_floor`.
        self._avg_wage = config.average_wage
        self._wage_bill = 0
        self._revenue = 0
        # Per agent, this month: revenue received, wages paid, wages received.
        self._agent_revenue = np.zeros(n, dtype=np.int64)
        self._agent_wages_paid = np.zeros(n, dtype=np.int64)
        self._agent_wage_income = np.zeros(n, dtype=np.int64)
        self._agent_welfare = np.zeros(n, dtype=np.int64)  # welfare received this month
        self._firm_sold = np.zeros(n, dtype=np.int64)  # units sold this month, per head
        # Per head: fractional output made but not yet a whole unit (in [0, 1)), and the firm's
        # share of the goods sold at its home market last month.
        self.firm_carry = np.zeros(n)
        self.firm_share_last = np.zeros(n)
        self._agent_member_income = np.zeros(n, dtype=np.int64)  # co-op distributions received
        self._bailouts = 0  # coins paid by the treasury to state firms this month
        # Monthly payroll (used only with `monthly_payroll`): per head this month's payroll
        # bucket (-1 for none), the N + 1 buckets of heads in the order appended, the position
        # of the activation now running, and per employer the workers it has paid this month.
        self._payroll_slot = np.full(n, -1, dtype=np.int64)
        self._payroll_due: list[list[int]] = [[] for _ in range(n + 1)]
        self._activation_pos = 0
        self._payroll_paid: dict[int, set[int]] = {}
        # Per node, this month: tax coins by kind leaving the node (wage tax at the employer's
        # node, every other tax at the payer's home) and welfare received by residents.
        self._taxes = np.zeros((N_TAXES, k), dtype=np.int64)
        self._welfare = np.zeros(k, dtype=np.int64)
        # Output mode: goods on sale per firm owner, month spending per node, who spent what.
        self.goods: dict[int, int] = {}
        # Per firm owner: its units on sale made under a non-capitalist firm type, by type, so
        # revenue is routed by that type even if the firm ends before clearing. Units in
        # `goods` not counted here were made by a capitalist firm.
        self._goods_by_type: dict[int, dict[int, int]] = {}
        self.last_price = np.ones(graph.n_nodes)
        self._spent = np.zeros(k, dtype=np.int64)
        # Per destination node: coins spent there this month by each spender.
        self._spenders: list[dict[int, int]] = [{} for _ in range(k)]
        # _spent_from[i, j]: coins spent at node j this month by residents of node i.
        self._spent_from = np.zeros((k, k), dtype=np.int64)
        self._flows = np.zeros((_N_FLOW_TYPES, k, k), dtype=np.int64)
        self._month_price = np.full(k, np.nan)
        self._month_spent = np.zeros(k, dtype=np.int64)  # coins spent where it cleared
        self._month_spender_hhi: np.ndarray | None = None
        self._month_goods_sold = np.zeros(k, dtype=np.int64)
        self._demand_boost = np.ones(k)
        # The productivity dial (None while unset) and its accounts by home node.
        self._market_productivity: np.ndarray | None = None
        self._dial_expected = np.zeros(k)
        self._dial_units = np.zeros(k, dtype=np.int64)
        self._dial_dropped = np.zeros(k)
        if config.market_productivity is not None:
            self.set_market_productivity(config.market_productivity)
        self._update_destination_weights()
        self._init_money_state()
        self._init_firm_windows()
        self._init_capital()
        self._init_survival()
        self._init_public()

    def _init_firm_windows(self) -> None:
        """Firm windows (capital plan A, task 4; spec 4b-d). Kept only under `smooth_firing`,
        `exit_rule="net_worth"` or `capital_enabled`; draws no random number.

        Per head, pushed at step 10b (`_firm_month_end`), 0 for a head that is not a
        capitalist firm at that moment: this month's revenue (`firing_window` months), staff
        at month end (`investment_window` months), and profit = revenue - wages paid - wear -
        firm interest paid this month (`firing_window` months; ruling S14). A firm's rows are
        those since its founding month, which is included (ruling S2): `_firm_months()` gives
        the window's `available`, the firm's age before the push and its age + 1 after it."""
        cap = self.capital
        n = self.config.n_agents
        # Per head, this month: capital wear (coins; step 1c) and firm interest and
        # suspense paid on a capitalist's line at step 10.
        self._wear_month = np.zeros(n, dtype=np.int64)
        # milli-coins of wear not yet booked, per head (the firm's; 0 when it ends)
        self._wear_milli = np.zeros(n, dtype=np.int64)
        self._firm_interest_paid = np.zeros(n, dtype=np.int64)
        # principal a capitalist repaid on its line this month (survival task 6: the outlays)
        self._firm_principal_paid = np.zeros(n, dtype=np.int64)
        self._firm_windows_on = (
            cap.smooth_firing or cap.exit_rule in ("net_worth", "books") or cap.capital_enabled
        )
        self._firm_pushed = 0  # 1 between this month's push at 10b and the month's end
        # The exit rule (task 5; decision 1, spec 4b-c, e, f): a capitalist firm without staff
        # is dormant. Per head, the months in a row its firm has been dormant and has had a
        # negative trailing profit, counted at 10b (always allocated, reset when a firm ends).
        # Under "books" dormancy and the windows apply as under "net_worth" (survival plan A).
        self._exit_rule_on = cap.exit_rule in ("net_worth", "books")
        self._dormant_months = np.zeros(n, dtype=np.int64)
        self._loss_months = np.zeros(n, dtype=np.int64)
        haircut = _exact_fraction(cap.fire_sale_haircut)
        self._fire_sale = (haircut.numerator, haircut.denominator)
        if self._firm_windows_on:
            self._firm_revenue_window = Trailing(cap.firing_window, n)
            self._firm_staff_window = Trailing(cap.investment_window, n)
            self._firm_profit_window = Trailing(cap.firing_window, n)
            # F1's trailing revenue per head, fixed at the month's start (ruling N16): the sum
            # of the firm's rows and their number k (R = sum / k, 0 with no row).
            self._firm_revenue_sum = np.zeros(n, dtype=np.int64)
            self._firm_revenue_k = np.zeros(n, dtype=np.int64)

    @property
    def demand_boost(self) -> np.ndarray:
        """Per-node multiplier on shoppers' choice weights (read-only; see `set_demand_boost`)."""
        view = self._demand_boost.view()
        view.flags.writeable = False
        return view

    def set_demand_boost(self, boost) -> None:
        """Set the per-node demand multiplier, used from the next `step_month`.

        A shopper's chance of choosing a market among its options is proportional to
        `boost[node] * (1 / last_price[node]) ** price_sensitivity`. Needs one finite, strictly
        positive value per node; a copy is stored. Draws no random number and moves no money.
        In Wright mode (`revenue_rule="wright"`) the boost is accepted and has no effect.
        """
        try:
            arr = np.array(boost, dtype=float)
        except (TypeError, ValueError):
            raise ValueError(f"boost must be a sequence of numbers, got {boost!r}") from None
        k = self.graph.n_nodes
        if arr.shape != (k,):
            raise ValueError(f"boost must have one value per node ({k}), got shape {arr.shape}")
        if not (np.isfinite(arr).all() and (arr > 0).all()):
            raise ValueError("boost must be finite and strictly positive")
        self._demand_boost = arr

    def set_market_productivity(self, factors) -> None:
        """Set the per-node productivity factor A_i, used from the next activation.

        Firm output is computed at `A_i * productivity`, with i the firm's home node. Needs one
        finite, strictly positive value per node; a copy is stored. Draws no random number and
        moves no money. The dial accounts (`dial_accounts`) start from zero at the first call
        and go on accumulating across later calls.
        """
        try:
            arr = np.array(factors, dtype=float)
        except (TypeError, ValueError):
            raise ValueError(f"factors must be a sequence of numbers, got {factors!r}") from None
        k = self.graph.n_nodes
        if arr.shape != (k,):
            raise ValueError(f"factors must have one value per node ({k}), got shape {arr.shape}")
        if not (np.isfinite(arr).all() and (arr > 0).all()):
            raise ValueError("factors must be finite and strictly positive")
        if self._market_productivity is None:
            # Carry already held is output the dial did not make: book it as expected, so that
            # units + carry + dropped == expected holds from any starting state.
            self._dial_expected += np.bincount(self.home, weights=self.firm_carry, minlength=k)
        self._market_productivity = arr

    def dial_accounts(self) -> dict[str, np.ndarray]:
        """Cumulative production accounts by the firm's home node, since the dial was set.

        "expected": sum over activations of the producer's share `output_units(n, rho, A*f)/n`;
        "units": whole units production added; "dropped": `firm_carry` dropped at endings.
        Zeros while the dial is unset. Copies. "expected" is booked at the home node at
        activation, while carry and "dropped" follow the owner's current home, so with mobility > 0
        the per-node identity units + carry + dropped == expected can drift; the sum over nodes
        holds. The capital-bonus output is counted in both "expected" and "units"; carry held when
        the dial is first set is booked into "expected"."""
        return {"expected": self._dial_expected.copy(), "units": self._dial_units.copy(),
                "dropped": self._dial_dropped.copy()}

    def total_money(self) -> int:
        return (
            int(self.money.sum())
            + int(self.firm_cash.sum())
            + self.pool
            + int(self._spent.sum())
            + self.treasury
            + (0 if self.fund is None else self.fund.balance)
        )

    def money_created(self) -> int:
        """C: coins created by the banks' recapitalisations (and behind the guarantee fund)
        plus issued minus withdrawn coins."""
        fund = 0 if self.fund is None else self.fund.created
        return sum(bank.created for bank in self.banks) + self._issued_net + fund

    def money_identity_gap(self) -> int:
        """M + E - L - (M0 + E0 + C), E, L and E0 summed over banks; 0 whenever the books are
        right."""
        equity = sum(bank.equity for bank in self.banks)
        loans = sum(bank.loans for bank in self.banks)
        equity0 = sum(bank.equity0 for bank in self.banks)
        return (
            self.total_money() + equity - loans - (self._money0 + equity0 + self.money_created())
        )

    def _activate(self, a: int) -> None:
        """SR1 for active actor a (chosen by S1 in `step_month`). Under `wage_search` H1 is
        the search (`_search_rule`), with H1's draw as its fallback. Under
        `occupational_founding`, at an agent's first activation of the month (preflight S11,
        Amendment 3), a jobless agent with no firm searches first and weighs founding
        (`_considers_founding`) only if it was not hired; an employee weighs founding first
        and, if it founds, does not search."""
        done = False
        if self._occupational_on and self._first_activation[a]:
            self._first_activation[a] = False
            if self.employer[a] < 0 and self.firm_type[a] == NO_FIRM:
                self._search_rule(a)
                done = True
                if self.employer[a] < 0 and self._considers_founding(a):
                    self._occupational_found(a)
            elif self._considers_founding(a):
                self._occupational_found(a)
                done = True
        if done:
            pass
        elif self._search_on:
            self._search_rule(a)
        else:
            self._hiring_rule(a)
        self._migration_rule(a)
        self._expenditure_rule(a)
        if self.config.revenue_rule == "wright":
            self._market_sample_rule(a)
        else:
            self._production_rule(a)
        self._firing_rule(a)
        self._wage_payment_rule(a)

    def step_month(self) -> MonthRecord:
        """Rule 1M: N activations, each of an actor chosen uniformly (S1).

        With a non-default `money_config` the money steps run in the order of the module
        docstring ("Money and prices"); the step numbers below refer to it.
        """
        if self._money_on:
            self._money_save_last_month()  # step 1, before the counters are zeroed
        if self._books_on:
            self._start_cash_month()  # after step 1 read last month's draws
        self._wage_bill = 0
        self._revenue = 0
        if self._pf_on:
            self._capwage_tax = 0
        self._agent_revenue[:] = 0
        self._learning_month = 0
        self._agent_wages_paid[:] = 0
        self._agent_wage_income[:] = 0
        self._agent_welfare[:] = 0
        self._firm_sold[:] = 0
        self._cap_units[:] = 0
        if self._posted_on:
            self._wage_unpaid[:] = False  # this month's distress flag (ruling N1)
            self._arrears_month[:] = False
            # no wage of this month is paid yet (cleared again at the payroll slots); read by
            # `_payroll_owed` at 7b (task 10 fix round 2)
            self._payroll_paid.clear()
            self._paid_month[:] = False
        self._agent_member_income[:] = 0
        self._coop_revenue[:] = 0
        self._coop_paid[:] = 0
        self._bailouts = 0
        if self._state_on:
            self._state_revenue[:] = 0
            self._state_wages[:] = 0
            self._bailout[:] = 0
        self._flows[:] = 0
        self._taxes[:] = 0
        self._welfare[:] = 0
        self._deaths = 0
        if self._capital_records:
            self._exits = []
        if self._survival_records:
            self._pool = dict.fromkeys(POOL_TERMS, 0)
        if self._capital_on:
            # the profit tax deducts last month's firm interest (paid at step 10)
            self._firm_interest_last[:] = self._firm_interest_paid
            self._failed_month = 0
            self._scrapped_month = 0
            self._listed_month = 0
            self._used_sold_month = 0
            self._orphan_listed_month = 0
            self._invested_units[:] = 0
            self._invested_coins[:] = 0
        self._wear_month[:] = 0
        self._firm_interest_paid[:] = 0
        self._firm_principal_paid[:] = 0
        if self._firm_windows_on:
            self._firm_month_start()
        if self._money_on:
            self._money_month_start()  # steps 1 (bank's month) to 7
        if self.config.revenue_rule == "output":
            self._update_destination_weights()
        n = self.config.n_agents
        sequence = self.rng.integers(n, size=n)
        if self.config.monthly_payroll:
            self._draw_payroll_slots()
            for pos, a in enumerate(sequence.tolist()):
                self._activation_pos = pos
                self._activate(a)
                self._run_payroll(pos)
            self._run_payroll(n)
        else:
            for a in sequence:
                self._activate(int(a))
        if self.capital.monthly_production:
            self._monthly_production()  # step 8b
        if self.config.revenue_rule == "output":
            if self._pf_on:
                self._public_purchases()  # step 9, just before clearing (task 4)
            self._clear_markets()
        if self._money_on:
            self._money_after_clearing()  # step 10
        if self._firm_windows_on:
            self._firm_month_end()  # step 10b
        if self._coops_on:
            self._coop_month_end()
        if self._state_on:
            self.state_revenue_last[:] = self._state_revenue
            self._state_month_end()
        if self.policy.wealth_tax_rate > 0:
            self._wealth_tax_step()
        if self.policy.death_rate > 0:
            self._death_step()
        if self._money_on:
            self._money_month_end_bank()  # step 15
        # The treasury also fills without a policy (state payouts, ended firms' cash); with
        # neither, it is always 0 and the step does not run.
        if self._pf_on or self.policy.is_active or self.treasury > 0:
            self._welfare_step()
        if self._money_on:
            self._money_month_after_welfare()  # step 17
        self.month += 1
        return self._record()


def run(economy: Economy, n_months: int) -> list[MonthRecord]:
    """Advance `economy` by `n_months` months and return one record per month."""
    if n_months < 0:
        raise ValueError(f"n_months must be non-negative, got {n_months}")
    return [economy.step_month() for _ in range(n_months)]
