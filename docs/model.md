# The rules of the model

Agent economy of capitalists, workers and unemployed on a graph of market nodes.

With `revenue_rule="wright"` this is the Social Relations (SR) model of Wright,
"The social architecture of capitalism", arXiv:cond-mat/0401053, section 2. Rules were checked
against the arXiv LaTeX source; labels are the paper's. Money is whole coins, so every
"interval [x, y]" below is the whole numbers x to y, both end points included (the paper's
money is real-valued; its wage rule W1 already says "discrete interval"). <w> = (w_a + w_b) / 2
is the average wage. An actor is a capitalist if it has employees, a worker if it has an
employer, and unemployed otherwise. Agent i starts at node i mod K (K nodes) with M/N coins,
unemployed.

One activation of actor a (S1: a is chosen uniformly from all N actors) applies, in order:

1. H1(a), hiring: if a is unemployed, choose c from the actors without an employer (a
   included) with probability proportional to m_c times a node weight (below). If
   m_c > <w>, c hires a. If c is a itself no hire happens, since no actor employs itself.
2. Migration (output mode only, skipped when `mobility` is 0): if a is unemployed and holds
   no goods on sale this month, and its node has neighbours, then with probability
   `mobility` a picks one neighbour uniformly and moves there if that node's
   `attractiveness()` (employed residents / residents / last price, 0 for an empty node) is
   strictly higher than its own node's. The mover carries its money.
3. E1, expenditure: choose a consumer b uniformly from all actors except a; draw m uniformly
   from [0, m_b] and take m coins from b. Wright mode: the coins go to the market value pool
   V. Output mode: the coins go to one destination node's month spending (below) and wait
   there until the month-end clearing.
4. Wright mode, M1 market sample: if a is a worker or a capitalist, draw m uniformly from
   [0, V] and move it from V to the firm owner (a's employer, or a itself if a capitalist).
   Output mode, production: if a is a worker, add one unit of goods to its employer's stock.
5. F1(a), firing: if a is a capitalist, fire u = max(|W_a| - floor(m_a / <w>), 0) of its
   employees, chosen uniformly without replacement.
6. W1(a), wage payment: for each remaining employee of a, draw w uniformly from [w_a, w_b];
   if a holds fewer than w coins, draw w from [0, m_a] instead; move w coins from a to the
   employee. Wages are paid from the employer's money in both modes.

Monthly payroll (`monthly_payroll`, off by default; a change to W1, causal-credit spec 4.1).
W1 no longer runs inside an activation. After the month's activation sequence is drawn, every
head with staff of a capitalist or state firm, in index order, gets a payroll slot s in
[0, N - 1] (one `integers(N, size=k)` call). A firm founded at activation t (capitalist in H1,
or a state firm's manager) gets the slot t + 1 + integers(N - t - 1), or N when t = N - 1,
replacing any earlier slot. Payroll bucket s runs right after activation s, bucket N after the
last activation: a head still holding that slot and with staff runs W1 (a capitalist) or the
state wage rule (a state firm, so its bailout draw and any firing for lack of cash happen
there); its slot is then cleared. Each employer pays each employee at most once a month: a
firm ended and founded again, or rehiring a worker it already paid, skips that worker. A
capitalist firing a worker (F1) it has not paid this month pays that worker's wage at the
firing, by W1's draw and shortfall rule (final pay), also a worker hired after payday; a
worker hired after payday and kept is paid at next month's slot. A head never activated still
pays at its slot. H1 and F1 stay at every activation. Off, none of this runs and no number is
drawn.

One month (rule 1M) is N activations. The class shares Wright reports (N = 1000,
M = 100,000, wages [10, 90]) are about 71.2% workers, 12.3% capitalists and 16.6% unemployed.

Revenue modes:

- `"wright"`: firms' revenue is the M1 draw from V, so it arrives during the month. Needs a
  one-node graph; migration never happens.
- `"output"`: firms' revenue comes from selling goods at month end. Goods are on sale at the
  firm owner's home node. Each node clears at price = month spending / goods
  (`market.clear_market`); firm owners there are paid in proportion to their goods (leftover
  coins to the largest stock), and that spending is final. A node with goods but no spending
  has no price. A node without goods refunds every spender exactly what it spent there. Then
  all goods perish. A node keeps its last price (`last_price`, 1 at the start) through
  months without a price.

Node weights in H1: a candidate living at a's node has weight m_c * q, one at a neighbouring
node m_c * p, others 0, where p / q is `reach` as the fraction nearest to it with
q <= 2**20 (exact for 0, 1, 0.5, 0.1, ...). On a graph without edges q = 1, so a single
market draws exactly as Wright's H1. The head of a co-op or state firm (system, below) weighs
m_c plus its firm's cash, the firm's capital.

Spending destination in output mode: b's coins go to b's home node or one of its neighbours,
chosen with probability proportional to demand_boost[node] * (1 / last_price[node]) **
price_sensitivity (the boost is 1 unless an experiment sets it), using the last prices and the
boost as they stood at the start of the month. If b's node has no neighbours, no
destination is drawn.

`total_money()` is the agents' money plus firm cash (system, below) plus V (Wright mode) plus
the coins spent this month and not yet cleared (output mode) plus the treasury (policy,
below); it is constant.
`flows[SPENDING, i, j]` is money spent at node j by agents living at node i when they spent
it, counted at clearing and only for markets that had goods (refunds are not flows).
`flows[WAGES, i, j]` is wages paid by an employer living at i to a worker living at j (and
co-op distributions, below). Both
have a zero diagonal. `flows[MIGRATION, i, j]` is the money carried by agents who moved from i
to j during the month.

Policy (output mode only; see `policy.PolicyConfig`). With no active lever none of these steps
runs (but see welfare) and no random draw is added.

- Wage tax: of each wage w actually paid, `income_tax(w)` goes to the treasury and the worker
  receives the rest. `flows[WAGES]` counts the net coins. The tax leaves the employer's money,
  so `taxes[WAGE_TAX, k]` counts it at the employer's home k.
- Profit tax: at clearing, an owner paid revenue r pays `income_tax(max(r - wages paid this
  month, 0))`, capped at r (a guard: with rates up to 1 the cap cannot bind), and keeps the
  rest; counted at the owner's home.
- Wealth tax: after clearing, `wealth_tax(m)` of each agent's money m goes to the treasury,
  counted at the agent's home; so does `wealth_tax(firm_cash)` of each co-op's reserve,
  counted at the co-op's market (state cash is public and untaxed). Runs only when
  `wealth_tax_rate` > 0.
- Deaths: then, only when `death_rate` > 0, one uniform number is drawn per agent in a single
  call and each agent whose number is below `death_rate` dies (in index order). Of a dead
  agent's money, `estate_tax(m)` goes to the treasury, counted at its home. A dead worker's
  job ends as by a firing. The heir takes the same index and inherits the home, the money
  left after estate tax and any employees (a dead owner's firm carries on). Deaths run after
  clearing, when all goods have been sold or have perished, so there are never goods on sale
  to inherit. The month's per-agent bookkeeping (revenue, wages paid and received) stays with
  the slot. `generation[i]` counts the deaths in slot i.
- Welfare: after deaths, the treasury pays an equal whole share to every agent, or to every
  agent unemployed at that moment (`welfare_target`); the indivisible remainder stays. Only
  the treasury above the reserve target (state firms, below) is shared out. This step also
  runs without an active lever whenever the treasury holds money (it fills from state
  payouts and ended firms' cash, below); with neither, the treasury is always 0.
  `welfare[k]` counts what residents of k receive, `agent_welfare[i]` what agent i receives.
  Under `public_finance` (public finance task 2) the step runs every month and pays
  unemployment insurance (set at a layoff, a closure or a distress exit, `_separation`; taxed
  as a wage) and means-tested assistance instead, from the treasury above the reserve, pro
  rata when short (`_public_finance_step`); both count as welfare, gross. One public employer
  per node (task 3; firm type `system.PUBLIC`, its manager drawn at init by `_public_rng`)
  posts vacancies at 6c from the annual budget and the public wage, hires through the job
  search, makes no goods, never fires, closes or moves, and its payroll (manager included) is
  paid from the treasury at step 16 in the same joint split, laying off staff it cannot pay.
  Government purchases (task 4) are set aside at step 16 from the budget left after the
  entitlements and the payroll, and spent at step 9 at each node by population (floors only),
  as part of its spending (`_public_purchases`); at a node without goods they return to the
  treasury.

Per node k, inflow minus outflow of all flows, minus `taxes[:, k]`, plus `welfare[k]`, plus
`public.public_wages_by_node[k]` under `public_finance` (gross public wages received there;
their tax is wage tax at the employee's node), plus `public.purchases_by_node[k]` (government
purchases spent at k's market, paid to its sellers; task 4), is the month's change in the
money of k's residents, but only while no firm holds cash: co-op and state firm cash belongs
to no resident, so with such firms total money conservation is the invariant instead (see
`record.MonthRecord`).

Economic system (output mode only; see `system.SystemConfig`). Every firm has a type,
`firm_type[head]` (`system.NO_FIRM` for an agent without staff). When H1 makes c hire a and c
has no staff yet, c founds a firm whose type is drawn from `firm_type_weights` with one uniform
number; when every firm is capitalist (the default) no number is drawn. The type stays while
the firm has staff, also through the head's death (the heir keeps the firm), and ends when the
last staff member goes (except by a co-op quit, below). `firm_cash[head]` is money held by the
firm apart from its head; it is counted in `total_money()`. Capitalist firms follow the rules
above.

Worker cooperatives (`firm_type == COOPERATIVE`). The head is a member and the staff are the
other members, so a co-op of n members has n producers: the head also produces when activated
(rule 4), and output is `output_units(n)`.

- Admission (H1): an unemployed a that draws a co-op head c joins with no cash condition when
  `coop_admission` is "open". Under "ward" it joins only if last_price[c's node] * (1 - c's
  share of last month's goods sold there) * (output_units(n + 1) - output_units(n)) exceeds
  c's distribution per member last month. Founding a co-op is as founding any firm.
- No firing (F1) and no wage payment (W1).
- Revenue for goods made by a co-op goes to its `firm_cash`, untaxed; if the co-op has ended
  before clearing it goes to the treasury (asset lock). Goods keep the type of the firm that
  made them, so revenue is routed by that type.
- Month end, after clearing and before the wealth tax: with R the month's revenue,
  floor(`coop_retention_rate` * R) stays in `firm_cash`; the rest is distributable. If that is
  under `coop_income_floor` * <w> a member (rounded up to whole coins), the remaining cash tops
  it up as far as it goes. Every member gets the same whole share (`agent_member_income`); the
  leftover coins stay. Each share is taxed at the income-tax rate, booked as wage tax at the
  co-op's node, and the net share is a `flows[WAGES]` flow from the co-op's node to the
  member's. A co-op whose share is below the floor (so its reserve is spent, but for under a
  coin a member) for `coop_exit_patience` months in a row dissolves: every member becomes
  unemployed and the firm ends.
- Quits: then, in a co-op that did not dissolve, each member other than the head quits with
  probability `coop_quit_rate` (one uniform number per member, none at rate 0) and becomes
  unemployed. A co-op left with its head alone carries on as a one-person co-op (the head
  still produces, is paid the distribution and can admit members); a member's death or
  firing, by contrast, still ends a co-op whose last other member goes.
- Whenever a firm of any type ends (last staff gone, or dissolution) its `firm_cash` goes to
  the treasury and its carry is dropped.

Members have an employer, so they never migrate; the head (of any firm, also a one-person
co-op) counts as a capitalist and the other members as workers. With no co-op possible
(weight 0) none of these steps runs.

State firms (`firm_type == STATE`). The head is a manager who, like a co-op head, produces
when activated (output `output_units(staff + 1)` at `state_productivity`) and is paid the
state wage. s = round((1 + `state_wage_premium`) * <w>) is the state wage and
cap(c) = floor((1 + `excess_employment`) * floor(firm_cash[c] / s)) the people, manager
included, the firm keeps on its pay roll (used for firing). R(c) = `state_revenue_last[c]` is
the revenue the firm received at last month's clearing, all of it, before any payout (0 for a
new firm); hiring is limited by hire_cap(c) = floor((1 + `excess_employment`) * R(c) / s).

- Founding (H1): when the drawn c has no staff and passes the cash condition and the founding
  type drawn is STATE, c does not found the firm: the manager is drawn uniformly (one
  integer) from the agents with no employer and no staff, a excluded, and hires a with no
  cash condition.
- Joining (H1): an unemployed a that draws a state head c with n staff joins if
  n + 2 <= hire_cap(c) (the staff after joining plus the manager); c's own money and cash
  play no part, so a state firm hires on last month's revenue.
- Revenue for goods made by a state firm goes to its `firm_cash`, untaxed (no profit tax); if
  the firm has ended before clearing it goes to the treasury, as for co-ops.
- Wages (W1, no random wage): the manager, then each employee, is paid s from `firm_cash`,
  less wage tax as usual. At the firm's first shortfall in a month one uniform number decides
  its bailout: below `bailout_prob`, the treasury tops up every shortfall that month as far as
  it holds (`bailouts` counts the coins); otherwise none. A granted bailout that finds the
  treasury empty before paying any coin counts as refused; one that paid some coins stays
  granted. A wage still short is paid with the cash left, possibly 0.
- Firing replaces F1 and follows W1 in the same activation: only if this month's bailout was
  refused, staff are fired, chosen uniformly without replacement, down to max(cap(c) - 1, 0).
- Month end, after clearing and the co-op step: a state firm whose revenue this month exceeds
  the wages it paid this month sends floor(`state_payout_rate` * surplus) of its cash to the
  treasury, which the welfare step pays out.
- Reserve: welfare keeps back floor(`state_reserve_share` * total_money()) in the treasury for
  bailouts and pays out only the excess.

With no state firm possible (weight 0) none of these steps runs or draws.

Money and prices (output mode only; see `money.MoneyConfig`). With the default config (bank,
price response and issuance off) none of the steps below runs, no random number is drawn and
`MonthRecord.monetary` is None. Otherwise one month runs in this order (steps marked * are new):

1. Save last month's values: per agent the expected income `_income_last` (gross wage income +
   co-op member income + welfare + max(revenue - wages paid, 0)); per head the sales
   `_revenue_last` and wage bill `_wages_paid_last` (capitalist: the owner's revenue and wages
   paid; co-op: the firm's revenue and its member distributions); the unemployed share
   `_unemployment_last`. With the trailing windows kept (credit on and `smooth_underwriting`,
   `hh_smoothing_trigger` or `bank_failure` "bankrupt"), push the income, sales and wage bill
   onto them. Then reset the month's counters and start the bank's month.
1b. * Bank reviews (`bank_choice_enabled` with several banks, `_bank_review_step`): accounts
    review their bank, a switch moving the whole balance; then January's dividend check.
1c. * Capital wear (`capital.capital_enabled`, `_wear_step`): installed units fail and the
    book amortises (module docstring, "Capital").
2. * January (month % 12 == 0, month >= 12): index the tax thresholds.
3. * Issuance arm: issue or withdraw this month's coins.
4. * Household interest accrual and instalments; charge-offs.
5. * Firm credit lines for the month (cash-flow test on last month; under
   `smooth_underwriting` on the trailing-window sales and wage bill over the firm's age).
6. * Wage resets due this month; then the mean wage index, <w>, state wage, co-op floor.
7. * Household borrowing (under `smooth_underwriting`: on trailing income, no top-up).
7b. * Investment orders (`capital.capital_enabled`, `_investment_step`): capitalist firms
    with staff buy used lots first, then order capital at their home market (module
    docstring, "Capital").
8. Activations (H1, migration, E1, production, F1, W1); under `monthly_payroll` the payroll
   slots are drawn after the activation sequence and W1 runs in the payroll buckets.
9. Clearing.
10. * Firm interest accrual and repayment, rollover or default (under `smooth_underwriting`
    the rollover test on the trailing window including this month).
11. Co-op month end.
12-14. State month end; wealth tax; deaths.
15. * Bank month end: profit, bank tax, payout, recapitalisation (under `bank_failure`
    "bankrupt": payout by bank shares, and a bail-in instead: of the holders of money, or of
    the failed bank's own uninsured creditors and then the guarantee fund under
    `bail_in_rule` "own_creditors"); under `deposit_rates` deposit interest first and next
    month's deposit rates last.
16. Welfare.
17. * Price index from this month's clearing; reference prices of firms founded this month;
    policy rate for next month.
17b. * Investors (`bank_failure` "bankrupt" only, `_investor_step`): below the capital target,
    households buy new bank shares if the bank's last-12-month cash profit beats holding
    money; then the bank records its month-end equity.
17c. * Settlement (`clearing_enabled` only, `_settlement_step`): the clearing ledger is netted
    into the banks' reserves, after the month's last payment; then the standing facility
    (`_standing_facility`): interest on advances to the treasury, repayment from surplus
    reserves, advances against loan collateral for a shortfall (`illiquid` beyond it).
18. Record.

Price index (step 17): the month's price level is `money.price_level` of this month's
clearing; the index is the mean of the last `price_index_months` levels, months without a
price left out. A month without prices adds nothing: the index keeps its value and the month's
inflation is 0. The policy rate for next month: fixed at `policy_rate`, or the Taylor rule
(`money.taylor_rate`) on the rate in force, annual inflation index_t / index_(t-12) - 1
(the target, no gap, while that is not defined) and the unemployed share at month end.

Wages and prices (`price_response_enabled` only; off, every rule uses today's <w>): each
capitalist firm has a wage index W (`wage_index`), set at founding to the staff-weighted mean of
the capitalist firms (or 1, `new_firm_wage_index`), and W1 pays round(W x draw). Wages reset
on the firm's founding anniversaries every `wage_reset_months` (step 6, `money.wage_reset_growth`).
After the resets the mean index scales <w> in H1, F1, the marginal-revenue test, the state wage
and the co-op floor (decision 11). Each January from month 12 the tax thresholds are the
initial ones times I / I_ref, I_ref the index at the end of month 12.

Firm credit (bank and `firm_credit_enabled`; decisions 1, 5, 9): at step 5 each capitalist and
co-op firm not banned and not founded this month gets a line `money.line_limit` on last month's
sales and cash flow (state firms never borrow). In W1 a capitalist firm short of a wage borrows
the whole shortfall if it fits the unused line and the bank's room, else Wright's [0, m] rule
applies; a co-op borrows the gap when its reserve cannot top members up to the income floor.
H1's cash condition and F1 count money plus the unused line, capped at the bank's room (a line
the bank cannot fund is not counted). At step 10 the line falls due (`_firm_repayments`): paid
from this month's revenue and the account, rolled if the firm passes the cash-flow test on this
month, otherwise paid from the account with any shortfall a default:
written off, a legal cost to the treasury, the head barred for `hh_credit_ban` months. A
capitalist owner stays liable after the firm closes; a co-op's debt is recovered from its
reserve when it ends, the rest written off, its members not liable.

Interest counted when paid (`cash_interest_income`, spec 4.5): interest a borrower does not pay
(a missed household month, interest above an instalment, a rolled or defaulting firm) is held
per loan in suspense (`Bank.firm_suspense`, `HouseholdLoan.suspense`) instead of capitalised. It
is owed (in the borrower's debt, its unused line and the claim at death) but outside L and E;
payments go interest, then suspense, then principal, and paid suspense is income then. A
write-off loses only the principal and cancels the suspense.

Household credit (bank and `hh_credit_enabled`; decisions 6, 7): at step 4 each borrower's loans
accrue interest and the month's instalments fall due; they are paid in full, interest first, or
not at all, an unpaid month capitalising the interest (suspending it under 4.5). After
`hh_chargeoff_months` missed in a row the loans are written off and the agent is barred from
credit (firm and household) for `hh_credit_ban` months. At step 7, in index order, an agent not
barred whose money is below `hh_borrow_trigger` months of expected income y (last month's income
from every source) borrows up to `hh_borrow_target` x y, cut to the debt cap, the payment cap
and the bank's room, at the policy rate + `hh_spread` over `hh_loan_term` months. H1, F1 and the
wage floor count money net of consumer debt. At a death the bank is paid first from the estate
(whole coins of accrued interest, then suspense, then principal), any shortfall written off,
then the estate tax applies; the heir starts with no loans and no ban.

Underwriting on trailing windows (`smooth_underwriting`, spec 4.4): expected income y is the
mean of the last `underwriting_months` months of income (`window.Trailing`) over the full
window, months before the agent's start (the first month, or the month after a death for an
heir) counting as zero, so y grows with the history and 0 months gives y = 0 and no loan.
Step 7 then considers every agent with y > 0, and an agent with any household loan (so also
any missed instalment) takes no new one. A firm's line (step 5) and rollover test (step 10)
use the full-window trailing means of its sales and wage bill, months before its founding
counting as zero; the rollover test includes this month (a co-op's wages excepted, its
distributions come after).

Several banks (`banking.BankingConfig`, stage 3 plan A; spec 4b-f). `banks` lists the banks'
books; `bank` is `banks[0]` when there is exactly one, else None. Each agent's money sits at
`deposit_bank[i]` and each firm's cash at `cash_bank[head]` (set to the head's deposit bank at
founding). With one bank both are all zeros and nothing is drawn. With several, `_bank_rng` is
spawned from the economy's generator (leaving it as it was), `bank_footprints` and
`reachable_banks` come from `bank_choice`, and each agent starts at a bank drawn uniformly
among those reachable from its home node. Bank b's founding capital is
floor(`bank_equity_init` x D_b(0)), its share register its own depositors' month-0 money, and
its payout is split by shares (all to the treasury when it owns the banks). Households borrow
at their own bank, and a loan stays with its lender. A firm borrows at its main bank
(`_main_bank`: the cash bank of a co-op or state firm, the head's deposit bank otherwise),
against its line less what it owes at every bank. Step 4 is all-or-nothing per lender, own
bank first, then index order; an estate or an ending co-op's cash is split over its lenders
pari passu by claim; step 15 runs per bank in index order; investors (17b) take banks in
descending order of 12-month return on equity. A ban at any bank bars credit. Records sum over
banks, counting a borrower once.

Lenders (spec 4b-e). Every bank sees a firm's total debt across banks (the credit register):
its unused line at bank b is the line less `_firm_owed`, at most b's room and b's exposure room.
With `large_exposure_cap` a bank's claims on one borrower (`_exposure`: the slot's firm debt,
suspense and household debt there) stay within floor(cap x max(E_b, 0)), for firms and
households alike. A shortfall within the line that the main bank's room or cap cuts is a
refusal (counted, and the `credit_refused` trigger); with `second_lender` the firm then asks its
`second_bank` for the whole shortfall: the bank it already has, else the bank reachable from
its node, other than the main bank, with the most room (ties to the lower index; no draw). Step
10 runs per head over the banks it owes: the risk premium's PD, the rollover test and the
default judge the total debt, and the account pays its lenders pari passu by amount due
(controller ruling); a second relationship ends once nothing is owed there after step 10.

Bank choice (layer 2, `bank_choice_enabled` with several banks; spec 5 "Choice and switching").
`first_bank` keeps the month-0 labels. Two kinds of account review their bank at step 1b: each
agent's money, and each live co-op's cash. A capitalist head with staff (its money is the firm's
working account, its bank the firm's main bank) and a co-op review at `firm_review_hazard`,
every other agent at `hh_review_hazard`; state cash never reviews. One `_bank_rng.random(N)`
for the agents and one for the co-ops: an account reviews if its draw is below the hazard or a
trigger marked it last month. The triggers (each on under `review_triggers`): `credit_refused`,
the bank's room or exposure cap cut a loan the rules allowed (a household's X >= 1, a firm's
shortfall within its line) below 1, marking the borrower's account (a co-op's cash for a
co-op); `moved`, an agent migrated; `resolution`, a bail-in at the account's bank;
`dividend_cut`, checked at step 1b in January, a bank whose last-12-month payout
is 0 after a positive previous 12 months (a suspension, ruling S10). Reviewers go in index
order, agents first. Each compares its current bank with `bank_search_set` banks sampled
without replacement among those reachable from its node, a bank with a branch at the node
weighing q and one only next door p (H1's weights; `bank_choice.sample_candidates`), so the
current bank is always an option and a move never forces a switch. The choice is one
`_bank_rng.random()` against the logit (`choice_probabilities`) of `bank_utility`:
`rate_sensitivity` x deposit rate (0 until deposit rates exist) - `risk_penalty` x perceived PD
x the uninsured share max(balance - cover, 0) / balance (1 with the fund off, 0 at a zero
balance), plus `switch_cost` at the current bank. The perceived PD is `perceived_pd` of the
bank's 12-month cash profit against its equity at the window's start (the investors' windows,
kept per bank under choice). A switch posts the whole balance old -> new bank and relabels the
account; loans stay with their lenders, so a firm may owe two banks.

Pricing and deposit rates (layer 2; spec 4b-d, 4b-k). Under `main_bank_pricing` the firm's main
bank prices its loan at step 10 as before, on the firm's own record (the PD of what it owes
against its cash flow, capped at `firm_pd_target` p*); any other lender has no record and uses
PD = min(max(cash-flow PD, class hazard), p*). The class hazard (`_class_hazard`) is firm
defaults (heads) per firm loan-month (heads with debt at step 10) over the last 12 months,
across all banks, for firms under 12 months old or older ones; 0 with no loan-months. Under
`deposit_rates` each bank starts at `deposit_rate_init` x the policy rate. At the start of step
15 every account (agents' money, firm cash, the treasury when it banks at bank 0) earns its
bank's monthly rate on its balance, the milli-coins carried per account; the bank pays it from
equity (`pay_out` "deposit_interest", a cost in its profit), nothing posted. At the end of
step 15 each rate moves by U(0, `deposit_rate_step`) (one `_bank_rng.random(B)`), up when the
bank's funding gap (L_b + the month's net outflow - D_b) / max(D_b, 1) is above 0, down
otherwise, clipped to [0, policy rate]. With one bank `_bank_rng` is spawned for it.

Reserves (layer 1, `books.BankBooks`, index B the central bank, CB). Each bank starts with
reserves R_b = D_b(0) + E_b(0). Every coin moving between accounts posts payer bank -> payee
bank, and reserves move at once (gross), or under `clearing_enabled` go into the clearing
ledger and are settled net at step 17c (`BankBooks.settle`), which ends the month with the same
reserves; a payment inside one bank moves none. The treasury's account is at the CB under
`treasury_at_cb` (`_treasury_bank`), else at bank 0, and a treasury at the CB is never bailed
in (decision 5). E1 posts the spender's bank -> CB (the coins wait there), clearing posts
CB -> the owner, the firm or the treasury, or back to the spender as a refund; issuance moves
between the CB and the accounts; lending, repayment, death claims and co-op recovery between
the account and its lender; bank tax and legal costs to the treasury, payouts to the holders,
an investment from the investor's bank; a recapitalisation from the treasury's account, a
created one CB -> b. Taxes, wages, co-op distributions, state payouts,
bailouts, welfare and the asset lock post between the accounts they move. Each bank keeps
R_b + L_b = D_b + A_b + E_b exactly (`bank_identity_gaps()`), D_b from `deposits_by_bank()`
and A_b the CB's advances. Under "recapitalise" the treasury's part, min(sum of the needs,
treasury), is split over the failed banks' needs pro rata after every bank's tax and payout,
the rest created. `MonetaryRecord.banks` (`record.BanksRecord`) records each bank's books
whenever the banking config is not the default.

Bail-in (layer 0, `bail_in_rule` "own_creditors", `_bail_in_bank`). A failed bank's loss falls
only on its own creditors: shareholders, then the uninsured part of its depositors' balances
pro rata, then the guarantee fund, up to the bank's insured total; the fund takes one share
per coin it pays and is paid dividends on them. Insured balances (min(balance, cover) per
account) are never cut. A fund short of coins borrows from the treasury and the CB creates the
rest (a plan-A stand-in for plan B's levy). A remainder beyond that (all of it with the fund
off) stays as negative equity and the bank is flagged `insolvent`, with its `deficit`, for
plan B's resolution; so is a bank whose holders of money hold less than its loss under
"all_holders". An insolvent bank is bailed in again only for a loss beyond its deficit, not
as a new failure; the deficit follows its equity, and the flag ends when equity is back at 0.

Accounting identity: M + E - L = M0 + E0 + C every month (`money_identity_gap()` is 0), with
M = `total_money()`, E the bank's equity, L its loans, M0 and E0 their starting values
(E0 = floor(`bank_equity_init` * M0), a book entry, not coins) and C the recorded money
creation: coins the bank's recapitalisations created, plus coins created behind the guarantee
fund, plus issued minus withdrawn coins.

Capital (`capital.CapitalConfig`, capital plan A). With the default config nothing runs and
nothing is drawn. When it records (`record_firms`, or any switch on), each firm's founding month is
kept for every type (`_founded_month`, also with money off, a write that draws nothing), the month's
exits are noted as (head, founding month, month, cause, firm type) at `_end_firm` (`_exits`, reset
at the start of each month; a dissolved co-op's cause is "dissolved", a firm whose last staff
member goes "last_worker"), and step 18 adds `record.CapitalRecord` as `MonthRecord.capital`.
A non-default config needs revenue rule "output"; `capital_enabled` needs `bank_enabled`.
Under `smooth_firing`, `exit_rule="net_worth"` or `capital_enabled` the firm windows are pushed
at step 10b, after step 10 (`_init_firm_windows`). Under `smooth_firing` (spec 4b-d) F1 of a
capitalist keeps floor(2 (R + credit money) / 2<w>) staff, R its mean revenue over the months the
firm has existed (founding month included; 0 in it), fixed at the start of the month, the
mean not floored before doubling.
Under `exit_rule="net_worth"` (decision 1, spec 4b-c, e, f) a capitalist firm whose last worker
goes is dormant: no staff, so its head counts as unemployed (or as a worker if it takes a job),
but the type, founding month, windows and line debt stay, nothing is recorded, and the heir of a
dormant owner keeps it all. A dormant head does not migrate and is not drawn as a state firm's
manager; drawn in H1 while unemployed, it passes the cash condition and rehires as the same
firm (no type draw, no founding; a payroll slot as at founding). Step 10 treats it as not alive,
so its line is called. At step 10b, after the push, each capitalist head counts its dormant
months and its months of negative mean profit in a row, and closes (`_close_firm`: staff fired
with final pay under monthly payroll, then `_end_firm`) for the first of: a line default this
month ("default"), net worth (money - household debt + book - firm debt) below
`net_worth_floor` ("bankrupt"), `exit_patience` loss months with a positive liquidation value
(book at the fire-sale haircut) ("voluntary"), more than `dormancy_max` dormant months
("dormant"). Every cause is judged before any firm closes. Co-op and state firms are unchanged.
Under `capital_enabled` (decisions 3-4, spec 4b-c, k) each head keeps its installed capital as
vintages [units, unit cost in milli-coins, step month installed], oldest first (`_vintages`);
the heir keeps them. Book value is linear over `book_life` (`capital.vintage_book`, integer
milli-coins). At step 1c, heads with capital in index order and vintages oldest first, each
vintage loses binomial(units, `depreciation`) units; the month's wear per head (book at the
last month end minus book after the failures, plus the milli-coins carried in `_wear_milli`)
goes into `_wear_month` in whole coins, and the rest carries to the next month. The coins of a
capital order that buys no unit join the carry at clearing, so they are next month's wear. A
capitalist producer's activation with capital K > 0 adds one more unit when a uniform draw is
below `capital_bonus` x min(1, K / (`capital_per_worker` x staff)); under `monthly_production`
`capital_bonus` x coverage x staff is added to the month's output. Taxable profit also deducts
the month's wear and last month's firm interest. Every capital draw comes from `_capital_rng`,
spawned after the banks' generator and only under `capital_enabled`. Book value enters net
worth and the liquidation value.
The used-capital market (spec 4b-b): a firm that ends holding capital lists its vintages as one
lot [seller, node, units, unit price, months listed] at the former owner's home node, at
max(1, floor(`fire_sale_haircut` x book / units)) coins a unit; a firm the head founds again
starts without capital. Units a firm had on order or pending when it ended are listed the same
way at clearing, as the former owner's lot. At step 7b, before the market orders, every
investing head's wanted units and budget are taken, and each lot, oldest first (ties to the
lower seller), is split over the heads living at its node or a neighbour (never its seller, and
only while its price is below the buyer's most recent local market price), pro rata to their
effective demand, unmet wanted units capped by budget at the lot price (`capital.allocate_units`'
largest remainder). Payment goes at once to the seller's account, but while the former owner owes on
its line, the proceeds pay its lenders first, pari passu (suspense, then principal); step 10
collects the rest from the owner as before. Bought units are pending at the price paid and are
installed at clearing with the market's units; the market order is for the units still wanted.
At step 10b each lot on offer this month ages a month; after `used_unsold_months` unsold it is
scrapped (recovery 0). The used market draws nothing. `capital_identity_gap()` (installed +
pending + listed units against start + bought - failed - scrapped) stays 0.
Investment from internal funds (spec "Investment", "Financing", 4b-a, c, j): at step 7b each
capitalist head with staff, in index order, targets K* = ceil(`capital_per_worker` x the exact
mean of its staff window over the months the firm has existed) (`capital.capital_target`; 0 in
the founding month) and wants nothing unless installed + pending units are below
(1 - `investment_band`) K*; then K* - installed - pending, cut to ceil(`max_capital_growth` x
installed) once it holds capital (`capital.capital_wanted`). Under `return_gate` it orders only
if `capital.expected_unit_return` (bonus x (1 - its share of last month's goods at its market)
/ `capital_per_worker` - `depreciation`) exceeds (policy rate + `firm_spread`) / 12. It spends
min(ceil(units x last price at home), budget), budget = money - household debt - the wage
reserve, and no order below one unit's price. The wage reserve, also kept by E1's spending cap,
is max(`cash_buffer_months`, 1 if `owner_keeps_payroll`) months of the mean wage per staff
member. The coins wait at the CB as spending at the home node (`_capital_orders`, apart from
E1's spenders). At clearing a market with goods gives the orders `capital.allocate_units`
units (largest remainder over the whole market's goods and spending): bought and pending, then
installed at the end of step 9 as a vintage of this month at floor(1000 x coins / units)
milli-coins a unit; an order buying 0 units is still final spending. A market without goods
refunds the orders. Investment draws nothing.

Firm survival (`survival.SurvivalConfig`, survival plan A). With the default config nothing runs
and nothing is drawn; `record_survival` (or any switch on) adds `record.SurvivalRecord` as
`MonthRecord.survival` at step 18. A non-default config needs revenue rule "output",
`bank_enabled`, `monthly_payroll` and `price_response_enabled`; `wage_search` needs
`smooth_firing`; `firm_books` and `exit_rule="books"` go together (`_check_survival`, run
before the other checks). `_survival_rng` is spawned after `_capital_rng` only under
`wage_search` or `vacancy_wages`. Under `exit_rule="books"` dormancy and the firm windows apply
as under "net_worth", and the exit causes are the book causes, `capital.BOOK_EXIT_CAUSES`
(task 10, below).

Under `posted_wage` (task 3) W1 draws nothing: a capitalist pays each unpaid worker its posted
wage round(index x `average_wage`) at its payroll slot, borrows what its line allows of a
shortfall, and splits what it then holds pro rata (`_pay_posted`); a worker paid less is in
arrears and the head's wage is unpaid this month (reset at month start). A final pay (F1, a
move) takes the same rule, and a closure pays its unpaid staff together, pro rata. At step 6
<w> becomes the staff-weighted mean posted wage (`_mean_posted`), which the co-op floor, the
state wage and twice <w> follow.

Under `wage_search` (task 4; spec amendment R1, R2) each node's `last_price`, spending and units
sold are pushed at 10b into node windows (`firing_window` months), and step 1 keeps last month's
units sold per head (`_sold_last`). p_hat (`_price_estimate`) is the node's revenue per unit over
that window (window spending / window units; the mean price where no unit sold), the same for
every firm at the node and for a founder, None (the n_MR test skipped) where the node has never
cleared. n_MR (`survival.wanted_staff`) counts the m-th worker's exact revenue under
the node's clearing rule, S [q_m / (Q_o + q_m) - q_(m-1) / (Q_o + q_(m-1))], S = p_hat x last
month's node units, Q_o the other firms' units. At step 6c (`_vacancy_step`) each capitalist
head, staffed or dormant, fixes n*_v, the smaller of n_MR and the affordable staff
(`_affordable_staff`: the largest n whose wages still due this month the credit money covers and
whose next month's wages the rest plus the revenue those n earn at p_hat covers, amendment R4),
so a firm posts no vacancy it would fire at once; its live vacancies are n*_v less its current
staff (`_vacancies`), none in its founding month. F1 of a capitalist fires at once down to n* =
min(n_MR, the same affordable staff with the live credit money and the staff paid so far), which
also caps the month's n*_v; who goes is drawn as before (economy generator).

Under `wage_search` (task 5) H1 is wage-directed search (`_search_rule`). At step 1d
(`_survival_month_start`) each unemployed seeker's reservation wage decays by
`reservation_decay`, one `_survival_rng.random(N)` marks who searches on the job (below
`otj_search`) and the hire counters reset. A seeker is an unemployed agent with no firm (a
dormant head never searches), a worker of a capitalist firm at its first activation of the month
if marked, or one in arrears (certain; the flag clears at that search). It samples
`search_sample` live vacancies of capitalist firms at its node (weight q) and neighbours (p),
never its own employer's (`_best_offer`: without replacement on `_survival_rng`; with at most
beta tickets all are taken, and a tie between firms is drawn, ruling S11), and takes the highest
posted wage: unemployed at or above its reservation wage (set to the employer's posted wage at
every separation; a never-employed agent's starts at the mean posted wage at its node, else the
economy's, else <w>), on the job above its posted wage (at or above it in arrears). A move pays
the final pay, leaves as `_fire` would and is hired; a first hire into a dormant firm draws its
payroll slot from `_survival_rng` (ruling S6). An unemployed seeker with no acceptable offer
falls back to H1's draw (economy generator) over agents with no employer, capitalist heads
excluded; a drawn co-op or state head keeps its rule (preflight N8), and a drawn agent with no
firm founds (`_may_found`) when its own money net of household debt exceeds w_f, a first hire
pays by n_MR at p_hat (skipped before the node has cleared) and w_f is at least the seeker's
reservation wage. w_f is what that seeker, its first hire, asks: its reservation wage rounded up
to a whole coin, at most the posted wage at the mean posted wage of its node and neighbours
(spec amendment R3: the channel by which unemployment, through the decaying reservation wages,
lowers wages).

Under `vacancy_wages` (task 6) step 1d flags each capitalist firm whose vacancies posted at last
month's step 6c drew no hire (`_unfilled`) and counts its months in a row without a vacancy
(`_full_months`). Step 6's reset is `survival.reset_growth`: `wage_indexation` x inflation since
the reset, plus under `rent_sharing` `rent_share` x the growth of revenue per worker since then,
at least 0, with no slack term and no catch-up. Then each capitalist (index order; each reads
only its own state, and every draw is `_survival_rng`'s) cuts its index by eps = random x
`raise_step` after `cut_patience` months without a vacancy or in distress (funds below its
buffer and a negative trailing mean profit, the founding month left out), else raises it by eps
when its vacancy went unfilled and it is not short of its buffer, if one more hire still passes
step 6c's tests at the new posted wage (`_hire_pays_at`); otherwise the wage holds. At 10b the
outlay window (wages + interest and suspense + principal paid) is pushed and the buffer set
(`_set_buffers`, `survival.buffer_coins`), under `vacancy_wages` or `firm_books`.

Under `firm_books` (task 8) a capitalist firm's money is its `firm_cash` at its `cash_bank`
(`_books_firm`), apart from its owner's: revenue less profit tax is paid into it; wages (W1's draw
and the posted wage alike, `_firm_funds`), line borrowing, step 10's repayment, capital orders and
used lots are paid from it, and refunded orders return to it. Its credit money is firm cash plus
its unused line (household debt no longer enters), its main bank is its cash bank, and its cash
is a business deposit like a co-op's (`_cash_accounts`: it reviews at `firm_review_hazard`, takes
the firm's `credit_refused` and every bank-wide trigger, and is insured), while the owner's money
reviews as a household's. A founder's cash condition (H1) is its own money net of household debt
above one wage (the posted wage it will pay, or <w> without posted wages); a capitalist founder
then moves `founding_equity` of that net money, at most `equity_months` wages, into firm cash
(`_equity`); a dormant firm keeps its cash. H1 weighs a capitalist head's money plus its firm
cash. The owner keeps no wage reserve; the investment budget is firm cash - buffer - step 10's
due (`_firm_due`). Task 9: the firm's undrawn profit (`_undrawn`: revenue less profit tax, wages,
wear and interest paid, from founding; may go negative) is drawn at 10b after the closures,
down to the buffer and the cash kept for wanted capital (`_owner_draws`, `survival.owner_draw`),
untaxed, into the owner's money; when firm cash and the unused line cannot meet a payroll bill
or step 10's due, an owner whose continuation test passes (`_owner_continues`) injects its own
net money (`_inject`, `_injected`). Step 1 counts an owner's draws (`_draws`) as its income,
not its firm's profit; the owner keeps next month's debt payment (`_firm_due`) in the firm
before drawing. Wealth and estate taxes never touch firm cash, so an heir keeps the firm and its
books.

Task 10 (exits on the books). At 10b a capitalist firm's loss months count a negative mean
profit over the months since founding, the founding month left out (`_profit_sums`), and it
closes for the first of: "distress_loan" (a line default at step 10 this month), "distress_wage"
(a posted wage paid short this month), and, only while its cash plus its capital at fire-sale
value covers what it owes (`_assets_cover`), "solvent_loss" (`exit_patience` loss months) or
"solvent_dormant" (dormant beyond `dormancy_max`). An insolvent firm keeps running until a
distress closes it; net worth and household debt close no firm. At closure the unpaid staff are
paid pro rata from what the firm holds, with no borrowing and no injection (`_closing`). Then
(`_end_books_firm`) its cash pays its lenders pari passu (suspense, principal, and any principal
step 10 wrote off this month, a recovery); under `guarantee` the owner's money net of household
debt pays what is left the same way; the rest is written off (the head banned for a distress
cause only). The principal written off this month and not recovered becomes the lenders' claim
on the firm's used lot (`_lot_claims`), paid pari passu from its sale before the former owner
gets anything (`_pay_lot_claims`, `Bank.recover`), and dropped once no lot of the seller is
left. The rest of the firm's cash and its bank shares go to the owner, not the treasury.
`firm_cash_gap()` checks that the capitalist firms' cash changes only by these booked flows.

Task 11 (profit pool, spec section 6), whenever the survival config records: E1 classes each
spending as a capitalist head's (dormant included) or anyone else's when it is made, per node;
clearing sums, at the markets with goods, that spending, the capital orders and all final
spending, and revenue is summed as capitalist (pre-tax) or not; wages are summed as capitalist
unless a state firm pays them (`_pool`, reset at month start). Step 18 records the pool's terms
(`_pool_record`). Nothing is drawn and no coin moves.

The working owner (`working_owner`, survival plan B task 2; spec "Working owner", preflight B1,
S9). The head of a capitalist firm produces at its own activation like a worker (and in
`_monthly_production`): a firm of s staff has `_producers` = s + 1, which sets
`output_units(n)` and the capital bonus's coverage. A firm whose staff leave is solo
(`_solo`), not dormant: `_firm_owner` keeps meaning "has staff" (so payroll slots and the
staff-weighted means are unchanged and a solo firm gets no slot until its first hire draws one
in `_vacancy_hire`), and `_runs_firm` (= `_firm_owner`, plus every capitalist head under
`working_owner`) is the mask of a running firm: step 5's line, step 10's "alive", monthly
production, the class (a solo owner is a capitalist: employed, never a seeker, never on
welfare as unemployed), attractiveness, dormancy (never, so neither "solvent_dormant" nor a
dormant injection refusal) and `MonthRecord.agent_firm`. n_MR and the affordable staff count
hires only, the owner's unit inframarginal (`survival.wanted_staff` and `affordable_staff` with
`owner=1`), in step 6c, F1, the raise test and the founding test (q(2) against q(1)); K* =
ceil(`capital_per_worker` x (mean staff + 1)), 0 in the founding month. Founding is plan A's
(with the first hire). A solo firm has no wage contract (review I1): the wage reset and the
raises and cuts skip it; at step 6c it posts the founder's cap, the local mean posted wage
(`_founding_wage`), and its hire tests (6c, `_hire_pays_at`) price the first hire there; its
hire sets the posted wage by R3 (the hire's reservation wage rounded up, capped at that mean;
without search H1 takes `_firm_founded`'s index) and indexation resumes from the price index
then. Off, `_runs_firm` is `_firm_owner` and every rule is plan A's. Nothing new is drawn (a
solo firm skipping the raises and cuts draws less from `_survival_rng`).

The owners' learning (`learning_exit`, survival plan B task 4; spec layer 3 "Belief" and
"Exit", Amendments 2 and 4, preflight B2, B4, B5, S1-S5). Each capitalist owner filters its
firm's real value added per producer before the profit tax, v = (revenue - wear - interest paid) / P
/ producers, with a local-level Kalman filter (`firm_learning.kalman_step`); P is this month's price
level (clearing precedes 10b), the trailing price index in a month with no priced sale
(`_learning_deflator`). One real unit at a node is p_hat / P (<w> / 2 / P before the node clears, 1
before any price level: `_price_scale`). The prior is set at founding: mean the v of
firms aged 0-12 that observed last month at the founder's node and its neighbours (else young
firms anywhere, else every observer, else one real unit), sd type_sd x one real unit, drift
variance `drift_var(sd, type_rho)`. At 10b, after `_book_undrawn`, each firm older than a month
observes (none in a month with no producer: a predict step only) with per-producer variance R0
(the cross-firm value fixed at last month's 10b; with fewer than two observers, one real unit
squared, the Poisson variance of a producer's output) for its first two observations and its
own mean producers x residual^2 after, divided by its producers. From the month after
founding, after the distress causes and while its assets cover its debt, it closes as
"outside_option" (`capital.LEARNING_EXIT_CAUSES`) when owning, expected profit (v_hat x P x
producers - posted wage x staff, less the profit tax on it when positive) + h x w (1 - u), is
worth less than not owning, w (1 - u) + u x b, + the monthly deposit rate x the firm's net
liquidation value (Amendment 3; w the node's mean posted wage net of income tax, u the seekers
over the seekers and employees (Amendment 4), b last month's welfare per recipient, all
published at step 6c, `_publish_stats`; h = `outside_h`, the owner's own h_i under layer 5);
this replaces "solvent_loss" and
"solvent_dormant", and the injection test is the same test. An heir keeps the belief; a
closure clears it. Nothing is drawn.

Founding as occupational choice (`occupational_founding`, survival plan B task 6; spec layer 5,
Amendments 2 and 3, preflight S10, S11, N3-N5, N9, N17, N18). Every agent has an h_i
(`_owner_h`), lognormal with median `outside_h` and log sd `h_dispersion`, drawn at init (the
first draws on `_firm_rng`) and again for an heir at the slot's reset. One valuation serves both
margins (Amendment 3): owning is worth expected monthly profit + h_i x w (1 - u), not owning the
outside income, w (1 - u) + u x b without a job (b last month's welfare per recipient,
`_welfare_share`, 0 when welfare goes to everyone) and its own posted wage with one; wages
enter net of the income tax they bear (`_after_tax`), welfare is untaxed, profit is net of the
profit tax. w (the node's mean posted wage), u (seekers over seekers + employees, Amendment 4;
plan A's searching share stays the Taylor rule's and the records') and b are published once a
month at step 6c (`_publish_stats`, under `learning_exit`) and both tests read them. A founder
founds when owning > not owning + r x its stake; the learning exit closes when owning < not
owning + r x L (r the owner's deposit bank's rate / 12). The founding test's expected profit is
the pre-tax prior mean a founder at the node gets x P (by `_set_prior`'s chain and
`_learning_deflator`; before any price level one real unit is worth its own price), less the
profit tax on it, also fixed at 6c. At its first activation of the month a jobless agent with no
firm searches first and weighs founding only if it was not hired; an employee weighs founding
against its own wage before its on-the-job search; both need net money > the founder's posted wage
(one month's payroll). The founder's posted wage (preflight S10, Review Focus 5) is min(the local
mean posted wage, ceil(the lower median reservation wage of the seekers at its node and
neighbours)), at least 1, the local mean with no seeker; a solo firm posts it again at every
step 6c and pays it at its hire. An employed founder gets its final pay and leaves by `_fire`;
the founder's equity is `founding_equity` at its posted wage; no slot, no hire. H1's founding
draw is retired (co-op and state foundings with it, N17): the fallback only joins an existing
co-op or state firm. Off, nothing is drawn and every rule is as before.
