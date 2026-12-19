# Public finance as real institutions: design

## Why

The project is an economy-engine simulator, so its public sector should work the way real ones
do.

Plan A's mixed-economy policy pays the whole tax take every month, in equal shares, to everyone
who has no job and no firm. It has no time limit, no work condition and no link to past wages.
Each recipient gets 2.2–2.8 net wages in plan A and 1.7–4.9 in plan B. No real scheme looks like
this (`.superpowers/sdd/2026-12-04-firm-survival-b/welfare-diagnosis.md`).

Plan A never read the benefit, so it decided nothing. Plan B's Amendment 3 put it into the
owner's outside option, and from then on it closed nearly every new firm at its first test.

Real tax money funds three things: cash benefits with strict eligibility, public employment and
purchases from firms. This design replaces the pooled payout with those three. How much each
agent can expect then follows from rules, not from tax take ÷ recipients. Nothing is tuned to
the survival or self-employment targets.

## Goals

- **Unemployment insurance (UI) and means-tested assistance,** with real eligibility, levels
  and duration.
- **Public employment** that hires and pays through the same labour market as firms, producing
  non-market services, as national accounts measure them, at cost.
- **Government purchases** of goods from firms with the rest of the budget.
- **An annual budget** set from revenue. The treasury balance absorbs monthly swings, as an
  automatic stabiliser.
- **The owner's and the founder's outside option** use the benefit that agent would actually
  get, and the vacancies on offer include public jobs.
- **Exact accounting:** money stays closed and every identity stays exact.
- **Bit-identical when off:** plan A and plan B arms are unchanged with the new regime off.

## Non-goals

- No change to tax rates, the founding and exit rules (Amendments 3–4) or production. The
  missing fixed operating cost stays an open question.
- No pensions, because the model has no ageing; this is stated as a limit.
- No government debt or bond market, so the treasury cannot borrow; this is stated as a limit.
- No separate health or education programmes. Both are part of public employment and purchases.

## Anti-goals

- No benefit level, public payroll or purchase share chosen to hit a survival or employment
  number.
- No quotas, no imposed orderings, and no layoffs ordered to hit a headcount.

## Approaches considered

1. **Owners lose welfare only.** Smallest change, and survival rises. But it leaves a benefit
   of 2–5 net wages that still sets every jobless agent's reservation wage and founding test.
2. **Two-tier benefits, with the rest as purchases from firms.** The benefits are realistic, but
   about 28% of income would go to buying private goods. Real government consumption is about
   18–20% of GDP, and roughly half of that is public employees' wages. This version would prop
   up firm revenue artificially.
3. **Two-tier benefits, public employment and purchases, from an annual budget (chosen).** This
   matches how real budgets are spent. Public jobs compete with firms for workers, which is a
   real force on wages, hiring and founding.

## The design

A new `PolicyConfig.public_finance` switch. Off (the default) keeps today's pooled payout. On
gives the regime below. Every parameter is calibration from a named source.

**The budget.**
- **Size:** each month the government may spend B = the mean monthly tax intake over the last
  12 months, the annual budget paid in twelfths. The treasury balance absorbs the gap between
  this month's intake and B.
- **Order of spending:**
  1. the entitlements (UI, assistance);
  2. the public payroll already contracted;
  3. purchases with the rest.
- **Shortfall:** if the treasury cannot cover the first two (there is no borrowing), both are
  paid pro rata and the shortfall is recorded.
- **Reserve:** the existing state-firm reserve stays as it is.

**Unemployment insurance.**
- **Who:** an employee whose job ends by layoff, its firm's closure or a distress exit. That
  includes public employees.
- **Who not:** voluntary quits, job-to-job moves, owners and former owners of their own firm.
  The self-employed are outside UI in the US and most of the OECD.
- **Level:** `ui_replacement` × last gross wage, default 0.5. The US pays 40–50%; the OECD's
  net replacement at the start of a spell is 55–65%.
- **Duration:** `ui_months`, default 6, the US standard of 26 weeks. Most of Europe pays for
  6–24 months; this is a sweep.
- **Ends:** when the agent is hired, founds a firm or runs out of months.

**Means-tested assistance.**
- **Who:** an agent with no job, no firm and no UI, whose money is below `assist_asset_test`
  months of the benefit (default 3).
- **Level:** `assist_share` × the mean net posted wage last month, default 0.3, inside the
  OECD's 20–40% of a median wage for a single adult.
- **Duration:** no time limit.

**Public employment.**
- **Employer:** one public employer per node.
- **Its output:** non-market services, not sold and counted at cost.
- **Size of its payroll:** `public_wage_share` × the budget left after entitlements, default 0.5.
  That is the share of compensation of employees in OECD general-government consumption, about
  half (OECD National Accounts).
- **Spread across nodes:** by population.
- **Public wage:** the mean private posted wage over the last 12 months, set each January at the
  wage reset. That is pay comparability, as in civil-service pay rules.
- **Hiring:** the public employer posts vacancies at that wage when its payroll is below budget.
  Seekers meet them in the same search as private vacancies. A seeker accepts if the wage beats
  its reservation wage.
- **Shrinking:** when the payroll is above budget, there is a hiring freeze, and attrition
  (quits, moves) closes the gap. Layoffs happen only when the treasury cannot pay the payroll,
  and laid-off public employees get UI.
- **Status of its workers:** public employees are employed. They count in u and the labour
  force like anyone with a job.

**Government purchases.**
- **How much:** the budget left after entitlements and the public payroll.
- **Where:** spent on consumption goods the next month. Each node's spending rises in proportion
  to its population.
- **How it clears:** through the same market as households, at the same price and through the
  same appeal shares. Firms book it as revenue like any other.

**The outside option** (Amendment 3's terms, with b replaced by the agent's own entitlement).
- **An owner deciding to close:** w̄(1 − u) + u × the assistance it would qualify for after
  closing, judged by its own money. It never counts UI.
- **A jobless agent deciding to found:** w̄(1 − u) + u × its current UI while months remain,
  else its assistance.
- **An employee:** its own net wage, unchanged.
- **w̄:** the mean posted wage over private and public vacancies.
- **Effect:** a laid-off worker gives up UI by founding, and an owner who closes gets none. That
  opens a real gap between the entry and exit thresholds without any added cost.

**Accounting.**
- Public wages are paid from the treasury and taxed like any wage.
- Purchases are household-like spending by the treasury.
- The profit pool gains the government terms: purchases count as demand. Public wages and
  transfers enter non-owners' income, and taxes leave it. The pool, money and per-node identities
  stay exact, with new record fields: UI, assistance, public payroll, public employment and
  purchases, by node.

## Left to the builder

- Where layoffs, quits and closures are told apart in the code. A per-agent "UI months left and
  amount" set at separation is expected.
- How the public employer sits in the firm arrays. It could be a new firm type that never sells
  and is never founded or closed by agents, or a separate structure. Either way it must not
  touch the H1, co-op or state-enterprise paths.
- Whether purchases enter at clearing as part of `spent` or as a separate buyer. Prices and
  appeal shares must come out the same either way.

## Evaluation

- Rerun the plan B arms with `public_finance` on, next to today's pooled rows.
- Sweep `ui_months` 6 / 12 and `assist_share` 0.2 / 0.4.
- Report the plan B measures:
  - survival at 1, 5 and 10 years;
  - hazard by age and by size;
  - heads share;
  - labour-force u.
- Report the public-finance measures, each against its real share where one exists:
  - UI and assistance spending, about 0.5–1% and about 1% of GDP;
  - public employment, 15–20% of jobs;
  - purchases;
  - the realised replacement rate;
  - the treasury balance.
- Nothing is tuned.

## Amendment 1 (2026-12-05): the budget releases the treasury balance

The final review found that the trailing-mean budget lets the treasury hoard money. A 12-month
mean of a growing intake runs about 5.5 months behind, so a surplus builds every month and
nothing spends it. In one run the treasury held 36% of all money for 300 months. Purchases
refunded at towns with no goods also stayed in the treasury for good.
(`docs/reports/Government budget rule for the ABM.md`.)

- **Budget:** B_t = the mean monthly tax intake over the last 12 months + max(treasury −
  reserve, 0) × `budget_release`, default 1/36 a month. The balance is spent down over about
  three years. This follows how real rules feed back from a stock or ledger: the Swiss
  compensation account, Norway's share of its fund, and US rainy-day caps. 1/36 is the
  modeller's choice, loosely after a Swiss three-year correction horizon. It is swept at 1/12
  and 1/60.
- **Nothing else changes.** Entitlements are paid first and are not capped by B. The payroll
  comes next and purchases take the rest. There is no borrowing. The buffer's size follows from
  growth and the release rate; there is no target.
- **Refunds:** purchases refunded at a town with no goods are added to next month's purchases,
  as an unspent appropriation carried forward.
- **A Markov-switching budget was considered and rejected.** It needs government debt, its
  regimes are exogenous, and no macro ABM uses one.
