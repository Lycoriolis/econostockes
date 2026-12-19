# Stage 6 design: economic systems and monopoly

Date: 2026-11-18. Status: draft for approval. Parent documents: `docs/foundation.md` (thesis Q1),
`docs/roadmap.md` (stage 6). Evidence: `docs/reports/Economic system parameters for ABM.md`, from four
research strands in `docs/research_notes/Economic system parameters for ABM/`.

Tags: **[decided]** you said it. **[proposal]** my call. Evidence tags as in the report: **E**
taken from evidence, **D** derived from evidence by a stated calculation, **M** modelling choice.

## 1. Intent

Compare capitalism, worker cooperatives, state ownership and a mixed economy on the same model,
and study when a market tips into monopoly **[decided]**. One tunable class holds the rules, and
the four systems are presets of it, so the policy search in stage 7 can explore systems in between
**[decided]**. The parameters are a core set chosen from the research report **[decided]**; the
rest stay documented there for later.

## 2. What changes in the model

Today a firm is an agent with employees, and the owner's money is the firm's money. Cooperatives
and state firms need a firm that holds money of its own: a cooperative keeps a reserve, and a state
firm's money belongs to the treasury, not to a person. So:

- **Firms become objects with their own account** **[proposal]**: a firm has a type, a home
  market, members or employees, an account, and a manager. A capitalist firm's account *is* its
  owner's money, so the capitalist rules and their results stay exactly as today.
- **A firm's type is fixed at founding.** Founding works as now: when an unemployed agent is
  hired by someone without an employer, that someone becomes the founder of a new firm. The
  system decides which type the new firm is.

With the system set to today's behaviour (capitalism, constant returns, cash hiring), seeded
results must be bit-identical to today.

## 3. The core parameters

Fourteen, in five groups. Values for the four presets; ranges are what experiments may sweep.

### Which firms exist

| Parameter | Meaning | Range | Cap. | Co-op | State | Mixed | Basis |
|---|---|---|---|---|---|---|---|
| `firm_type_weights` | Chance a new firm is capitalist, co-op or state | simplex | (1,0,0) | (0,1,0) | (0,0,1) | (0.95,0,0.05) | E: state 0.5–8% of employment (IMF) |

### Who decides and who gets the surplus

| Parameter | Meaning | Range | Cap. | Co-op | State | Mixed | Basis |
|---|---|---|---|---|---|---|---|
| `state_payout_rate` | Share of a state firm's monthly surplus sent to the treasury | 0.33–1 | — | — | 0.8 | 0.8 | E: IMF payout rules; Lange |
| `coop_retention_rate` | Share of a co-op's positive surplus kept in its reserve; the rest split equally among members | 0–0.5 | — | 0.2 | — | — | E (sign); value M |

The treasury pays what it receives from state firms out as an equal dividend, through the stage 2b
welfare step. A state firm's manager is a randomly chosen agent and takes no profit share (E: Lange,
Shleifer & Vishny).

### Pay and hiring

| Parameter | Meaning | Range | Cap. | Co-op | State | Mixed | Basis |
|---|---|---|---|---|---|---|---|
| `hire_rule` | When a capitalist firm adds a worker | cash / marginal revenue | cash | — | — | cash | E: Wright; D: marginal-revenue brake |
| `coop_admission` | When a co-op admits a member | open / Ward | — | open | — | — | E: co-ops are larger, so open; Ward as stress test |
| `state_wage_premium` | State wage over the mean capitalist wage, fixed, no random draw | 0–0.3 | — | — | 0.10 | 0.10 | E (sign): IMF; size M |
| `excess_employment` | Extra staff a state firm keeps above what its cash covers | 0–0.4 | — | — | 0.2 | 0.2 | E: Hsieh & Song 10–40% |

Under `hire_rule = cash` a capitalist firm hires and fires exactly as today. Under `marginal
revenue` it hires only while one more worker's revenue covers the average wage: revenue from one
more unit is price × (1 − the firm's share of goods in its market), a brake on monopoly that comes
from the model's own price rule (report, derived **D**). A co-op never fires; its pay falls instead
(E: Craig & Pencavel, Burdín & Dean, Pérotin).

### Survival

| Parameter | Meaning | Range | Cap. | Co-op | State | Mixed | Basis |
|---|---|---|---|---|---|---|---|
| `bailout_prob` | Chance that a state firm short of cash is topped up by the treasury | 0–1 | — | — | 0.95 | 0.95 | D: exit < 1% vs 12–13% (Hsieh & Song), 1 − σ ≈ ratio |
| `coop_exit_patience` | Months with income per member below a floor and an empty reserve before a co-op dissolves | 1–24 | — | 6 | — | — | M |
| `coop_income_floor` | That floor, as a share of the mean wage | 0–1 | — | 0.5 | — | — | M |

A capitalist firm ends as today, when its last worker goes. A state firm not bailed out sheds
workers like a capitalist one.

### Technology and concentration (the same in every system)

| Parameter | Meaning | Range | All presets | Basis |
|---|---|---|---|---|
| `scale_exponent` | Output of a firm with n workers is n^ρ, rounded to whole goods | 0.9–1.3 | 1.0 | E: Basu & Fernald, near 1 |
| `state_productivity` | State output relative to the same staff elsewhere | 0.5–1 | 0.8 (state firms only) | D: 0.8 / 1.2 ≈ 0.67 of private labour productivity, inside 0.60–0.75 |
| `coop_productivity` | Co-op output relative to the same staff elsewhere | 0.9–1.15 | 1.0 | E (sign ≥ 1); size M |

The mixed preset also switches on stage 2b policy: income tax 30%, welfare to the unemployed
(D: tax take near the OECD average of 34% of output). Running the three pure firm systems with no
tax first, then the mixed economy, keeps ownership and redistribution apart (report, section on the
mixed economy).

### Decisions after the first build (2026-11-18) **[decided]**

Building co-ops and state firms showed four problems; the project owner decided:

| Problem | Decision | New parameter |
|---|---|---|
| Welfare emptied the treasury monthly, so bailouts had nothing to draw on (state unemployment 44%) | The treasury keeps a reserve for bailouts, up to a target of a few months of the state wage bill; only the excess is paid out as welfare | `state_reserve_months` = 3 (M) |
| Every state firm took a non-producing manager (a third of people were managers) | A state manager also works and is paid the state wage | none |
| Co-ops froze at about 3 members (everyone founded in month 1; co-ops never fire) | Co-op members may quit each month to look for work | `coop_quit_rate` = 0.04 a month (E: Axtell's activation rate) |
| Co-op reserves held about 30% of all money | Reserves are taxable like any other wealth, so the wealth tax regulates them; no cap | none |

### Calibration decisions before the experiments (2026-11-18) **[decided]**

The first preset runs showed calibration artefacts; the project owner decided:

| Problem | Decision |
|---|---|
| State firms pay out profit monthly, so 91% cannot hire, which switches off overstaffing and most of the soft budget | A state firm's hiring limit is (1 + overstaffing) × last month's revenue ÷ the state wage, not its cash |
| The reserve of "3 months of state wages" is about 90% of all money in this model | The treasury holds back up to 5% of the total money stock (`state_reserve_share` = 0.05) and pays out the rest |
| The mixed preset drifts to 37% state employment from a 5% founding share | The founding weight is calibrated so state firms end near 5% of employment, by a stored calibration run |
| Co-op reserves hold 37% of money when no wealth tax is in force | The co-op preset is reported both without tax and with a 2% monthly wealth tax |
| Capitalist firms close at 23% a month (inherited from Wright) | Reported as a known property of the anchor, not changed |

## 4. Measures and checks

Every system is judged on the same scorecard, with the report's targets where they exist:

- **Capitalism (absolute):** wage share 0.55–0.66; firm-size tail exponent 1.0–1.1; monthly firm
  exit hazard 0.7–1.15%; class shares near Wright's.
- **Co-ops (relative to capitalism):** after a demand shock, pay falls and membership barely moves;
  dissolution hazard 0.71–0.75 times; firms no smaller.
- **State (relative to capitalism):** exit rate far below; labour productivity 0.60–0.75; staff
  above need; pay above.
- **Mixed:** tax take near 0.34 of output.
- **For all:** Gini and top share at a fixed point of the month; mobility at 1, 3 and 6 months;
  unemployment; output per head; local-market Herfindahl index (share of markets above 1,800 and
  1,000); firm-size distribution; firm exit hazard.

A labour income share that counts co-op member income is reported alongside the wage share, because
in a co-op economy wages over revenue is near 1 minus the retention rate by construction.

## 5. Experiments

A. **The four presets**, five seeds each, against their scorecards.
B. **Shock response by system:** the stage 5 demand dial, doubling demand at one market, under
   capitalism and co-ops: does pay move instead of jobs?
C. **Monopoly:** returns to scale ρ from 1.0 to 1.3, under cash hiring and under marginal-revenue
   hiring: when does a local market tip to one seller, and does the price-rule brake stop it?
D. **The soft budget constraint:** bailout chance from 0 to 1 under state ownership.
E. **Phases (thesis Q1):** whether any system produces a distinct oligarchic, stratified or mobile
   state, judged by the same pre-fixed boundary rule as stage 5.

## 6. Non-goals

Several goods and supply chains; probation and buy-in for co-op members; pay grades inside firms;
a central planner setting prices; antitrust rules; fixed costs. All are in the report for later.

## 7. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| 1 | One class of tunable rules, presets for the four systems, firms with their own accounts | Most flexible, needed for stage 7; firm accounts are a real model change | **Chosen** |
| 2 | Four separate economy classes | Simple per system, but no in-between systems and much duplication | Rejected |
| 3 | Keep firms as agents; fake co-op and state firms through taxes and transfers | No model change, but co-ops and state firms would not behave differently, only redistribute | Rejected |

## 8. Known limits

- One good: co-ops and state firms compete with capitalist ones only on the same product.
- Productivity differences are imposed parameters, not emergent; they are hypotheses to test.
- The bailout value comes from one country's history; it is swept, not trusted.
- No existing agent model switches ownership within one population, so there is no benchmark for
  the comparison itself.
