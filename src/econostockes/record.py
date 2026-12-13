"""Monthly record of an economy run: class sizes, money and flows per market node."""

from dataclasses import dataclass, field

import numpy as np

# Flow types, the first index of `MonthRecord.flows`.
SPENDING = 0
WAGES = 1
MIGRATION = 2

# Class columns of `MonthRecord.class_counts`, also the values of `Economy.class_of()`.
CAPITALISTS = 0
WORKERS = 1
UNEMPLOYED = 2


@dataclass(frozen=True)
class MonthRecord:
    """State at the end of one month, for an economy of K market nodes.

    `class_counts[k, c]` is the number of agents of class `c` living at node `k`;
    `node_money[k]` the money they hold. Firm cash (co-ops, state firms) belongs to no person
    and is not in `node_money`, so once such firms exist the per-node identity of flows,
    taxes and welfare explaining the change in `node_money` (inflow - outflow - taxes[:, k] +
    welfare[k], + `public.public_wages_by_node[k]` + `public.purchases_by_node[k]` under public
    finance) no longer holds; total money
    conservation is the invariant then. `flows[t, i, j]` is the money of flow type `t`
    moved from node `i` to node `j` during the month. `wage_bill` and `revenue` are
    the month's totals of wages paid and firm revenue received; `wage_bill` does not include
    co-op member distributions (those are in `agent_member_income` and in `flows[WAGES]`).
    `agent_money`, `agent_home` and `agent_class` (a class constant above) are per-agent copies
    of the state at month end, each of shape `(N,)`.

    Policy fields: `treasury` is the state's money at month end; `taxes[t, k]` the coins of
    tax kind `t` (see `policy`) leaving node `k` as tax. For profit, wealth and estate tax
    that is tax paid by residents of `k`; wage tax is booked at the employer's node, since it
    leaves the employer's money (the worker never holds it). `flows[WAGES]` is therefore net
    of wage tax. `welfare[k]` is the coins received by residents of node `k`; `deaths` the
    number of agents who died. Also per agent, shape `(N,)`, int64 copies: before any tax,
    `agent_revenue` (revenue received this month into the agent's own money; a co-op's
    or state firm's revenue goes to its firm cash and is not counted), `agent_wages_paid` and
    `agent_wage_income` (wages paid and received, gross); and `agent_welfare`, the welfare
    received this month (zeros when nothing was paid), so that `agent_money - agent_welfare`
    is each agent's money just before the month-end payout.

    Firm fields (see `system`), per agent, shape `(N,)`: `agent_firm[i]` is the head of the
    firm agent i works in or heads (i itself for a head), -1 otherwise; `firm_type[i]` is the
    type of the firm headed by i (`system.NO_FIRM` for a non-head); `firm_cash[i]` the cash
    held by that firm apart from the head's money; `firm_sold[i]` the units of goods the firm
    headed by i sold this month; `agent_member_income[i]` the cooperative distributions agent
    i received this month. `bailouts` is the coins the treasury paid to state firms this month.

    `monetary` is the month's `MonetaryRecord` (money, credit and prices), or None when the
    economy runs with the default `money.MoneyConfig` (bank, price response and issuance off).
    `capital` is the month's `CapitalRecord`, or None unless the economy's
    `capital.CapitalConfig` records (`records`: `record_firms` or any switch on).
    `spent` (int64 `(K,)`) is the coins that cleared at each node (0 where no goods were on sale)
    and `spender_hhi` (float `(K,)`) the Herfindahl index of the spenders there, the sum over
    spenders of (coins spent there / `spent`)^2, nan where nothing cleared; both None unless
    `EconomyConfig.record_spenders`.
    `survival` is the month's `SurvivalRecord`, or None unless the economy's
    `survival.SurvivalConfig` records (`records`: `record_survival` or any switch on).
    """

    month: int
    total_money: int
    class_counts: np.ndarray
    node_money: np.ndarray
    price: np.ndarray
    goods_sold: np.ndarray
    flows: np.ndarray
    wage_bill: int
    revenue: int
    agent_money: np.ndarray
    agent_home: np.ndarray
    agent_class: np.ndarray
    treasury: int
    taxes: np.ndarray
    welfare: np.ndarray
    deaths: int
    agent_revenue: np.ndarray
    agent_wages_paid: np.ndarray
    agent_wage_income: np.ndarray
    agent_welfare: np.ndarray
    agent_firm: np.ndarray
    firm_type: np.ndarray
    firm_cash: np.ndarray
    firm_sold: np.ndarray
    agent_member_income: np.ndarray
    bailouts: int
    monetary: "MonetaryRecord | None" = None
    capital: "CapitalRecord | None" = None
    survival: "SurvivalRecord | None" = None
    public: "PublicRecord | None" = None
    spent: np.ndarray | None = None
    spender_hhi: np.ndarray | None = None


@dataclass(frozen=True)
class CapitalRecord:
    """Firms at the end of one month (`MonthRecord.capital`, capital plan A), all copies.

    Months here are step months: `MonthRecord.month` - 1.

    Per agent, int64 arrays of shape `(N,)`, indexed by head: `born` the month the firm headed
    by i was founded (`Economy._founded_month`; -1 for an agent heading no firm, so a dormant
    firm keeps it and an ended one shows -1); `staff` the firm's staff at month end, the head
    not counted (0 for a non-head); `net_worth` for a capitalist head (dormant included) the exit
    rule's net worth (`Economy._net_worth`: money - household debt + book - firm debt and
    suspense), plus the firm's cash under `firm_books` (survival task 11; 0 without books), the
    company's part (book - firm debt and suspense + firm cash) at no less than 0 when the owner
    is not liable for it (`firm_books` without `guarantee`); for every other agent its money
    minus its household debt and minus the firm debt and suspense it still owes (a former
    owner's; none for a co-op head, whose debt is the co-op's); `capital` the
    installed units; `book` their book value in coins (floor of the milli-coin value) at this
    step month; `invested_units` and `invested_coins` the units installed this month (new and
    used) and the coins paid for them (units of a firm that ended before clearing are listed,
    not installed, and are in neither); `wear` this month's wear in coins (step 1c: book before
    minus after plus the milli-coins carried, in whole coins; the rest carries on).

    `exits` is the list of firms that ended this month, each (head, born, month, cause, firm_type), firm_type the type at closure (`system`), in the
    order they ended, with cause one of `capital.EXIT_CAUSES`.

    Scalars (int): `dormant` the dormant firms at month end; this month's `failed_units` (units
    lost to failures), `used_listed` (units listed on the used market this month: closures
    holding capital, and units on order of a firm that ended before clearing), `used_sold`
    (used units bought at step 7b), `used_orphaned` (the part of `used_listed` that is units
    of a firm that ended before they were installed, listed on arrival at clearing) and
    `scrapped` (lots scrapped unsold after
    `used_unsold_months`). `invested_units` counts used units installed as well as new ones.
    """

    born: np.ndarray
    exits: list[tuple[int, int, int, str, int]]
    dormant: int
    net_worth: np.ndarray
    staff: np.ndarray
    capital: np.ndarray
    book: np.ndarray
    invested_units: np.ndarray
    invested_coins: np.ndarray
    wear: np.ndarray
    failed_units: int
    used_listed: int
    used_sold: int
    used_orphaned: int
    scrapped: int


@dataclass(frozen=True)
class SurvivalRecord:
    """The labour market and the firm books at the end of one month (`MonthRecord.survival`,
    survival plan A), all copies. Every field is 0 (NaN for the floats, False for `arrears`)
    until the task that fills it.

    Per head, int64 arrays of shape `(N,)` (0 for an agent heading no capitalist firm):
    `posted_wage` the posted wage in coins (task 3); `vacancies` this month's vacancies and
    `hires` the hires through them (tasks 4-5); `draws` the owner draws, `injected` the
    owner's injections, `equity` the founding equity moved into firm cash (the step-4 debt draw of
    `_owner_debt_draw` can take it below 0), `undrawn` the
    profit not yet drawn (tasks 8-9); `buffer` the cash buffer in coins and `outlays` the
    trailing mean monthly outlay it is computed from (outlay-window sum / k, floored; 0 with
    no row), so that buffer days are 30 x cash / outlays (task 6, preflight ruling S9).

    Per agent, shape `(N,)`: `reservation` the reservation wage (float64, NaN when unset;
    task 5); `arrears` True for a worker whose last posted wage was not paid in full: still
    flagged, or paid short this month (a mover's flag clears at its move) (bool; task 3).

    Scalars (int): `searching_unemployed` the unemployed seekers, `vacancies_total`,
    `job_to_job` the hires of employed searchers, `arrears_quits` the workers who quit over
    arrears, `foundings` (tasks 4-5); `raises` and `cuts` of posted wages (task 6);
    `recoveries` coins recovered this month on written-off claims (the banks' `recovered`,
    summed; task 12) and `firm_cash_gap` the firm-cash identity's gap (0 when exact; tasks
    8, 10); the profit-pool terms (task 11,
    spec section 6; `Economy._pool_record`), coins this month at markets with goods: `profit`
    capitalist revenue (pre-tax) - capitalist wages paid, `owner_spending` E1 spending of
    capitalist heads (dormant included, classed at spend time), `investment` capital orders,
    `nonowner_net_saving` capitalist wages - everyone else's E1 spending,
    `noncapitalist_revenue` revenue booked to co-op, state or treasury, and
    `government_spending` (below); profit = owner_spending + investment + government_spending
    - nonowner_net_saving - noncapitalist_revenue, exactly.
    Plan B (layers 3-5), NaN / 0 until the task that fills them: per head `log_theta` (float,
    the firm's log productivity), `belief_mean` and `belief_var` (float, the owner's belief),
    `customer_stock` (float), `observation` (float, the month's observation, NaN when none),
    `producers` (int, 0 when not running a firm); per agent `owner_h` (float, the h_i of an
    owner's outside option); scalars (int) `solo_firms`, `occupational_foundings`,
    `learning_exits`.
    Scalars (float): `u_star` the Taylor rule's u* and `vu` the vacancy-unemployment ratio,
    NaN when undefined (task 7).
    """

    posted_wage: np.ndarray
    vacancies: np.ndarray
    hires: np.ndarray
    draws: np.ndarray
    injected: np.ndarray
    equity: np.ndarray
    buffer: np.ndarray
    undrawn: np.ndarray
    outlays: np.ndarray
    reservation: np.ndarray
    arrears: np.ndarray
    searching_unemployed: int
    vacancies_total: int
    job_to_job: int
    arrears_quits: int
    foundings: int
    raises: int
    cuts: int
    recoveries: int
    firm_cash_gap: int
    u_star: float
    vu: float
    profit: int
    owner_spending: int
    investment: int
    nonowner_net_saving: int
    noncapitalist_revenue: int
    # Plan B (firm types, learning, customer capital, working owner); filled by later tasks.
    log_theta: np.ndarray
    belief_mean: np.ndarray
    belief_var: np.ndarray
    customer_stock: np.ndarray
    observation: np.ndarray
    producers: np.ndarray
    owner_h: np.ndarray
    solo_firms: int
    occupational_foundings: int
    learning_exits: int
    # Public finance: coins the treasury spent on goods this month at markets with goods (0
    # when off; task 4, `PublicRecord.purchases_by_node` summed); the pool's
    # government term, profit = owner + investment + government - nonowner_net_saving -
    # noncapitalist_revenue.
    government_spending: int = 0


@dataclass(frozen=True)
class PublicRecord:
    """The public finances of one month (`MonthRecord.public`), None unless `public_finance`.

    Coins (int): `ui_paid` unemployment insurance, `assistance_paid`, `public_wages` the public
    payroll, all paid this month (pro rata when the treasury was short); `purchases_paid`
    government purchases debited from the treasury at step 9 (the last set-aside re-capped at
    the treasury above the reserve, split by population, floors only), `purchases_set_aside`
    the amount set aside at this month's step 16 for next month's purchases (the budget left
    after the entitlements and the payroll, plus this month's refunded purchases carried
    forward; spec Amendment 1), `shortfall` the sum of entitlements and payroll due minus
    paid, and `budget` the monthly budget in force at month end (the mean tax intake over the
    last 12 months plus the release of the treasury balance; spec Amendment 1).
    `budget_release_paid` (int): the release term of the budget read at this month's step 16,
    floor(max(treasury - reserve, 0) x `budget_release`). Counts (int): `ui_recipients`,
    `assist_recipients`, `public_employees`. Per agent, int64 `(N,)`: `ui_months_left`. Per
    node, int64 `(K,)`: `public_staff_by_node`, `purchases_by_node` (coins of purchases spent
    at each node's market with goods; their sum is `SurvivalRecord.government_spending`, and a
    term of the per-node identity).
    `intake`: this month's tax intake of every kind, the bank tax included, pushed into the
    annual budget's window. `public_vacancies` (int) and `public_vacancies_by_node` (int64
    `(K,)`): the public employers' vacancies posted at 6c (not in `SurvivalRecord.vacancies`).
    `public_employees` and `public_staff_by_node` count the managers (public employees too);
    `public_wages` is gross, its tax in `MonthRecord.taxes` (wage tax at the employee's node);
    `public_wages_by_node` (int64 `(K,)`) the gross public wages received by residents of each
    node, a term of the per-node identity (`MonthRecord`). `public_hires` (int): hires into
    public employers this month (not in `SurvivalRecord.hires`). `purchases_refunded` (int):
    the purchases returned to the treasury at nodes without goods (so the coins spent are
    `purchases_paid - purchases_refunded`). `transfers` (int): UI + assistance paid, gross;
    `nonowner_taxes` (int): the wage-type taxes only, i.e. the wage tax withheld this month on
    capitalist wages, public wages and UI (wealth, estate and bank taxes are not in it). With
    them the spec's narrative form of the pool (preflight S7) follows: S_n =
    nonowner_net_saving + public_wages + transfers - nonowner_taxes, and profit =
    owner_spending + investment + government_spending + (public_wages + transfers -
    nonowner_taxes) - S_n - noncapitalist_revenue.
    The realised replacement rate (task 6, preflight S8), over this month's UI recipients only
    (`ui_recipients`, paid or cut): `ui_base_paid` (int) the sum of their bases (`_ui_base`,
    the lost job's contracted gross wage), `ui_tax` (int) the tax withheld on their UI and
    `ui_base_net_paid` (int) the sum of their bases net of the income tax on each. Gross rate
    `ui_paid / ui_base_paid`, net rate `(ui_paid - ui_tax) / ui_base_net_paid`.
    `ui_by_node` and `assistance_by_node` (int64 `(K,)`): UI and assistance paid, gross, to
    the residents of each node; their sum is `MonthRecord.welfare`.
    When a public payroll is cut, staff above the payable positions are laid off, but the
    manager of a public employer is always kept, even when its own wage went unpaid.
    """

    ui_paid: int
    assistance_paid: int
    public_wages: int
    purchases_paid: int
    purchases_set_aside: int
    shortfall: int
    budget: int
    ui_recipients: int
    assist_recipients: int
    public_employees: int
    ui_months_left: np.ndarray
    public_staff_by_node: np.ndarray
    purchases_by_node: np.ndarray
    intake: int = 0
    public_vacancies: int = 0
    public_vacancies_by_node: np.ndarray = field(
        default_factory=lambda: np.zeros(0, dtype=np.int64))
    public_wages_by_node: np.ndarray = field(
        default_factory=lambda: np.zeros(0, dtype=np.int64))
    public_hires: int = 0
    purchases_refunded: int = 0
    transfers: int = 0
    nonowner_taxes: int = 0
    ui_base_paid: int = 0
    ui_tax: int = 0
    ui_base_net_paid: int = 0
    budget_release_paid: int = 0
    ui_by_node: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.int64))
    assistance_by_node: np.ndarray = field(
        default_factory=lambda: np.zeros(0, dtype=np.int64))


@dataclass(frozen=True)
class MonetaryRecord:
    """Money, credit and prices at the end of one month (`MonthRecord.monetary`).

    Present only when the economy's `money_config` is not the default. Prices: `price_level`
    is this month's spending-weighted mean node price (NaN if no market had a price);
    `price_index` the mean of the last `price_index_months` levels (NaN before the first);
    `inflation_month` index over last month's index, minus 1 (NaN in month 1, 0 in a month
    without prices); `inflation_year` index over the index 12 months before, minus 1 (NaN
    before 13 months of index). `policy_rate` is the annual rate in force this month;
    `mean_wage_index` the staff-weighted mean wage index of capitalist firms.

    Money: `money_stock` M = `Economy.total_money()`; `money_change` M at this month end minus
    M at last month end (M at the start, M0, for the first month); `loans` L and
    `bank_equity` E (0 without a bank); `created` C, the cumulative recorded money creation
    (bank recapitalisations created + issued - withdrawn); `identity_gap`
    M + E - L - (M0 + E0 + C), always 0; `issued` and `withdrawn` this month's issuance arm.
    `firms` counts capitalist and co-op heads at month end, `firms_with_loan` heads in debt
    at some point this month, `households_with_debt` agents with a household loan at month
    end. The fields from `new_loans` to `invested` are the bank's `BankMonth` for this
    month (0 without a bank), summed over banks, except `firm_defaults`: the firms that
    defaulted, each counted once however many lenders wrote it off.

    Per agent, shape `(N,)`: `agent_debt` household debt (principal + suspense) at month end,
    `agent_instalments` instalments due this month, `agent_income` the expected income used this
    month (last month's income, or its trailing mean under `smooth_underwriting`),
    `agent_bank_payout` bank profit paid out to the agent this month, `firm_debt` (principal +
    suspense) per head at month end, `wage_index` per head.

    `dgs_premium` is the premium the banks paid into the guarantee fund this month,
    `dgs_paid_in` the coins the fund paid into failed banks (from its balance, a treasury loan
    or creation) and `dgs_created` the created part. `deposit_interest` is the interest the
    banks paid on deposits this month (0 while `deposit_rates` is off).

    `banks` is the month's `BanksRecord` (one entry per bank), present whenever the economy's
    `banking.BankingConfig` is not the default, otherwise None.
    """

    price_level: float
    price_index: float
    inflation_month: float
    inflation_year: float
    policy_rate: float
    mean_wage_index: float
    money_stock: int
    money_change: int
    loans: int
    bank_equity: int
    created: int
    identity_gap: int
    issued: int
    withdrawn: int
    firms: int
    firms_with_loan: int
    households_with_debt: int
    new_loans: int
    principal_repaid: int
    interest_paid: int
    interest_capitalised: int
    firm_write_offs: int
    hh_write_offs: int
    legal_costs: int
    bank_tax: int
    bank_payout: int
    recap_from_treasury: int
    recap_created: int
    bank_failures: int
    firm_defaults: int
    hh_chargeoffs: int
    interest_suspended: int
    interest_cancelled: int
    bail_in: int
    invested: int
    agent_debt: np.ndarray
    agent_instalments: np.ndarray
    agent_income: np.ndarray
    agent_bank_payout: np.ndarray
    firm_debt: np.ndarray
    wage_index: np.ndarray
    banks: "BanksRecord | None" = None
    dgs_premium: int = 0
    dgs_paid_in: int = 0
    dgs_created: int = 0
    deposit_interest: int = 0


@dataclass(frozen=True)
class BanksRecord:
    """Each bank's books at the end of one month (`MonetaryRecord.banks`), int64 arrays of
    shape `(B,)` for B banks unless noted.

    Stocks: `reserves` R at the central bank, `deposits` D (`Economy.deposits_by_bank`),
    `loans` L, `equity` E, `advances` A from the central bank, and `book_gap`
    R + L - D - A - E, always 0. The month's flows: `new_loans`, `firm_write_offs`,
    `hh_write_offs`, `firm_defaults`, `interest_paid`, `bail_in` (creditors' coins cut) and
    `fund_paid` (the guarantee fund's coins paid in), from each bank's `BankMonth`;
    `insolvent` (bool) is a bank whose equity stayed below 0 after its bail-in at step 15 and
    the investors at 17b (ruling S4, left for plan B's resolution).
    `deposit_rate` is the annual rate each bank pays on deposits next month (float, set at the
    end of step 15; 0 while `deposit_rates` is off) and `deposit_interest` the coins it paid on
    deposits this month. The guarantee fund (0 when it is off), scalars: `dgs_fund` its balance,
    `fund_debt` owed to the treasury, `covered_deposits` the insured part of deposits and
    `cover` the cover in coins per account this month; `fund_created` the coins created
    behind the fund so far (a plan-A stand-in, ruling S8) and `insured_cut` the insured coins
    bail-ins cut this month, Σ max(min(before, cover) - after, 0) (0 by construction under
    "own_creditors"). `covered_by_bank` (int64 `(B,)`, None without the fund) is the covered part
    of each bank's deposits, summing to `covered_deposits`.
    The month's payments between banks (`books.BankBooks`, in either settlement mode):
    `net_position` each bank's inflow - outflow from payments, before the facility,
    `cb_position` the central bank's, `net_sum` their sum (always 0), and `gross_cleared` the
    coins posted between two different banks, the CB counted as one (a capitalist's revenue
    counts net of the revenue tax, the tax only when it leaves the CB). The facility moves
    reserves after settlement, so a bank's change in reserves over the month is `net_position`
    + its change in `advances` - `slf_interest`.
    The standing facility (step 17c, clearing only): `facility_draws` the advances taken this
    month, `illiquid` (bool) a bank that needed more than its collateral (flagged, advanced
    all the same; plan B resolves it) and `slf_interest` the interest paid to the treasury.
    Bank choice (layer 2, 0 while it is off): `reviews` the accounts that reviewed their bank
    at step 1b this month, `trigger_reviews` (int64, one entry per `banking.REVIEW_TRIGGERS`)
    those a trigger caused, by trigger (an account marked by two counts in both; an unmarked
    reviewer drew the hazard), `hh_switches` the agents' accounts that switched, capitalist
    heads with staff excepted, and `firm_switches` the live capitalist and co-op firms whose
    main bank changed (a capitalist head's account, a co-op's cash); each switch counts once.
    `deposit_bank` and `cash_bank` (int64 `(N,)`) are copies of the economy's labels at month
    end, and `cash_accounts` (bool `(N,)`, `Economy._cash_accounts()`) marks the heads whose
    firm's main bank is its cash account: co-ops, and capitalist firms under `firm_books`.
    Lenders (spec 4b-e), scalars: `firm_refusals` and `hh_refusals` the loans the rules allowed
    (a firm's shortfall within its line, a household's X >= 1) that the first bank asked (the
    firm's main bank, the household's own) cut by its room or the large-exposure cap this
    month; `firm_debt_total` the firm principal owed at every bank, of which `main_bank_debt`
    at each head's main bank and `second_bank_debt` at its second bank (the rest sits at a bank
    left after a switch); `firms_two_banks` the heads owing principal at two banks or more.
    `failure_episodes` (int64 `(B,)`) counts a bank's failure this month, resolved by a bail-in or
    by public recapitalisation, only if it began the month with equity above 0;
    `zero_equity` (bool `(B,)`) is equity <= 0 at record time.
    """

    reserves: np.ndarray
    deposits: np.ndarray
    loans: np.ndarray
    equity: np.ndarray
    advances: np.ndarray
    new_loans: np.ndarray
    firm_write_offs: np.ndarray
    hh_write_offs: np.ndarray
    firm_defaults: np.ndarray
    interest_paid: np.ndarray
    book_gap: np.ndarray
    deposit_rate: np.ndarray
    bail_in: np.ndarray
    fund_paid: np.ndarray
    insolvent: np.ndarray
    dgs_fund: int = 0
    fund_debt: int = 0
    covered_deposits: int = 0
    cover: int = 0
    fund_created: int = 0
    insured_cut: int = 0
    covered_by_bank: np.ndarray | None = None
    net_position: np.ndarray | None = None
    cb_position: int = 0
    net_sum: int = 0
    gross_cleared: int = 0
    facility_draws: np.ndarray | None = None
    illiquid: np.ndarray | None = None
    slf_interest: np.ndarray | None = None
    reviews: int = 0
    trigger_reviews: np.ndarray | None = None
    hh_switches: int = 0
    firm_switches: int = 0
    deposit_bank: np.ndarray | None = None
    cash_bank: np.ndarray | None = None
    cash_accounts: np.ndarray | None = None
    firm_refusals: int = 0
    hh_refusals: int = 0
    firm_debt_total: int = 0
    main_bank_debt: int = 0
    second_bank_debt: int = 0
    firms_two_banks: int = 0
    deposit_interest: np.ndarray | None = None
    failure_episodes: np.ndarray | None = None
    zero_equity: np.ndarray | None = None
