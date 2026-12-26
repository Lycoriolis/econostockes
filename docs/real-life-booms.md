# Does "fire" look like a real boom and crash?

Date: 2026-12-24. The targets and pass marks below were written **before** any run was scored.

## Why

The owner, 2026-12-24: *"i needed to show that the model is replicating real life behavior first, even
"fire' like what is that even ?"* Asked which behavior comes first: **booms and crashes**.

"Fire" is Claude's invention (`docs/company-reactions-design.md`): money rushing in makes hype, hype burns
faster when hot, heat pushes money out. It has never been compared with real booms.

## What real booms look like

Greenwood, Shleifer and You, *Bubbles for Fama* (November 2016 draft, [pdf][g]; published in the Journal of
Financial Economics, 2019). US industries 1928-2012, and sectors in 30 countries 1987-2013.
A **boom** is a price that at least doubles in two years. A **crash** is a 40% fall from any high in the two
years after the boom is first seen.

| | US | Other countries |
|---|---|---|
| Crash in any two years, boom or not | 14% | 25% |
| Crash after +50% | 19% (165 booms) | 36% |
| Crash after +100% | 54% (41) | 49% |
| Crash after +150% | 81% (16) | 67% |
| Average change in the two years after a doubling | 0% | +7% |
| The same, when there was no crash | +48% | +51% |
| High point after the boom is first seen, when it crashes | 5.8 months later, 29% higher | not read |
| Crashes with a single month of -20% or worse | 18 of 22 | not read |

So a boom is a warning, not a sentence: about half crash, the rest keep climbing, and nobody knows when.

[g]: https://research.njit.edu/leir/sites/research.leir/files/2016_Bubbles_Fama.pdf

## How the model is compared (Claude's choices)

- **One point of the model = one industry**, because the evidence is about industries. Single companies crash
  far more often.
- **Money around the point = the industry's market value.** This is the weakest link: total money is fixed in
  the model, while the total value of real industries is not. So "net of the market" and the study's extra
  five-year rule are left out.
- **The clock.** The model has no months. "Two years" is set to the length at which 14% of all moments are
  followed by a crash, so that row is used up and is not a target. If no length gives 10% to 18%, the setting fails.
- After a boom is counted, the same point is not counted again for two years. A point that fails counts as
  crashed, with its last value kept.
- **Rule for credit:** pure oil (`money_only_hype`, `equilibrium_lending`), chances never close.
- **Free settings:** credit 0, 1, 2, 4 and hype 1, 2, 4. The best pair is chosen on seeds 30 and 31, with its
  clock, by targets passed, then by total distance from the US column. It is tested once on seeds 32 to 36. The model
  gets its best shot, so a pass is modest evidence and a failure is strong evidence.
- **Twin without fire:** the same credit with hype off, and its own clock. In the model good news wears off
  by itself, which can look like a crash. Fire has to do better than that.

## Targets

At least 20 booms (+100%) are needed in the five test economies, otherwise the model makes no booms and fails.

- **B1.** 40% to 70% of booms crash.
- **B2.** Bigger booms are riskier: 14% to 45% crash after +50%, 60% to 90% after +150%, rising at each step.
- **B3.** Booms that do not crash keep climbing: at least +20% on average two years later.
- **B4.** On average a boom leads nowhere: between -20% and +20% two years later.
- **B5.** The high point of booms that crash comes 2.5 to 9 months later, 15% to 45% higher.
- **B6.** Crashes are sudden: at least 60% include a month of -20% or worse.

**What decides.** Fire stays as "a boom that crashes" if it passes at least five of the six, B1 and B2 among
them, and passes more than its twin. If the twin does as well, fire explains nothing extra. If B1 or B2
fails, the rule does not copy real booms and must be changed or dropped.

**Claude's guess, before running:** B6 passes because fires are sudden. B3 and B4 fail, because money in the
model always drifts back to normal, while real industries can keep growing.

## Outcome (2026-12-24)

**Fire fails, so by the rule above it must be changed or dropped.** It passes one target of six. The same economy
without fire passes three.

Chosen on seeds 30 and 31: credit 4, hype 1, two years = 16 units of model time (twin: 15). Tested once on seeds
32 to 36.

| | Real (US) | With fire | Without fire |
|---|---|---|---|
| Booms of +50% / +100% / +150% | 165 / 41 / 16 | 1285 / 192 / 31 | 1337 / 214 / 34 |
| Crash in any two years (sets the clock) | 14% | 13.5% | 13.3% |
| Crash after +50% | 19% | 28% | 31% |
| **B1** Crash after +100% | 54% | 39%, **fails** | 51%, passes |
| **B2** Crash after +150% | 81% | 52%, **fails** | 62%, passes |
| **B3** Booms that do not crash, two years later | +48% | -11%, **fails** | -11%, **fails** |
| **B4** Average after a boom | 0% | -21%, **fails** | -25%, **fails** |
| **B5** High point of booms that crash | 5.8 months, +29% | 4.7 months, +7%, **fails** | 3.4 months, +5%, **fails** |
| **B6** Crashes with a month of -20% or worse | 82% | 77%, passes | 69%, passes |

- **The guess was right** on B3, B4 and B6. The failure of B1 and B2 was not predicted.
- **B1 is a near miss** (39.1% against a floor of 40%), and one economy of the five gives 58%. The verdict does not
  hang on it: B2, B3, B4 and B5 fail too, and the twin does better.
- **Fire makes crashes after a boom rarer, not more common.** Checked after the result was known: with fire minus
  without, resampling the five economies, the 90% range is -18 to -1 points after +100% and -7 to -1 after +50%.
  After +150% it is -21 to +5, so unclear. Five economies is few, so these ranges are rough.
- **Strong fire leaves almost no booms.** On the two choosing economies, hype 4 gave 0 to 6 doublings, against 12 to
  92 with no hype. Likely reading, not tested: heat pushes money out before a boom can grow.
- **The base model has its own problem.** With or without fire, booms that survive fall by about 11%, in every one of
  the five economies (only about a quarter end higher). Likely reason, not tested: total money is fixed and always
  drifts back to normal, so nothing can keep growing.
- **The twin is not a success either.** It was not chosen for itself, and three of six is not a match with real booms.
