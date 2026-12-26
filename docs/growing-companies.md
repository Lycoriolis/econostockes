# Growing companies: making booms and crashes look real

Date: 2026-12-25. Follows `docs/real-life-booms.md`, where "fire" failed and was dropped (*owner*, 2026-12-24:
"Drop fire"). The owner then left the method open: *"i'll let you make it work by trial and error, the
simulation should work well and accurately"*. So the rules below are **Claude's**, found by trial and error.

## What was wrong

Every company was pulled back to an ordinary level, because each piece of news drew a new depth at random. So
nothing could keep growing, and booms that did not crash always faded.

## Real data

The owner allowed two downloads from [Ken French's library][f] (2026-12-25): the returns of 49 US industries and
of the whole market, every month since July 1926. `experiments/fluid/french_data.py` reads them, and
`experiments/fluid/growing.py` measures real and simulated histories with the same code.

**Check:** on the study's period, that code finds what the study found.

| | Study | Same rules, this data |
|---|---|---|
| Doublings, 1928 to March 2012 | 41 | 47 |
| of which crash | 54% | 51% |
| Average two years later | 0% | -1% |
| The same, when there was no crash | +48% | +40% |
| Crash after +150% | 81% (16 booms) | 74% (19) |

It is not the same data (the study adds newly listed firms), so small gaps are expected. The study also asks for +50%
in five years, to leave out mere recoveries. The test of "fire" skipped that rule, and it matters: without it, 40% of
doublings crash instead of 51%. Fire is still out: it did worse than its own twin.

[f]: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html

## The new rules

One company stands for one industry.

- **News lasts.** Each month, news changes what a company deserves, for good, with a very weak pull back.
- **News comes in bursts.** A big month makes the next ones bigger, for years.
- **The fluid brings the money**, late. How long a month is on the fluid's clock (`pace`) is measured, not chosen.
- **Some companies have bigger news than others**, and some follow the market more than others.
- **On average, news leads nowhere:** the expected change in the money deserved is about zero. So "the average
  boom leads nowhere" (B4) is partly built in, and is weak evidence.
- **The whole market** follows its real history from July 1926 to March 2014. The fluid only decides who gets
  which *share* of it.
- **No company disappears.** An industry does not.

## Dead ends

- **A nervous crowd** (news grows when a company holds far more money than usual). It gave realistic crash rates in
  sketches, but with the wrong counting rule and an invented market. Real industries do swing more when far from
  usual, above *and below*. Bursts of news alone already reproduce that, so the rule is off (`nerves` = 0).
- **One month = one unit of fluid time.** Money then comes far too late: a good month is followed by another one
  much more often than in real life (0.19 to 0.48 against 0.06).
- **A lot of credit with a fast clock.** Money sloshes, and a good month is followed by a *bad* one. Real
  industries do not do that.

- **Runs that froze.** With very poor companies next to very rich ones, most long runs stopped for good (one was left
  for nine hours). It was a mistake in the solver, not in the economy: friction between a full cell and a nearly empty
  one was based on their average, which threw the light cell about until its money went below zero. The lighter cell
  now sets a limit, a test covers it, and a stopped clock is an error instead of a silent wait.

## Rules for the final test, written before it runs

**Tuning uses ordinary months only**: 17 measures of size, tails, bursts and memory of monthly changes (`swings`). It
never sees a boom or a crash. The rules above were invented after seeing boom numbers for older versions, so this is
a fair test of the settings, but only a partly fair test of the rules.

**Test: once, on seeds 700 to 705**, on 80 x 80 cells, with two of them repeated on 115 x 115 to see if the
result depends on the grid, against the study's facts. Booms are counted exactly as in the study.

- **B1 to B6** as in `docs/real-life-booms.md`, unchanged.
- **B7.** Doublings are rare: 1% to 4% of two-year spans.
- **B8.** 10% to 18% of all moments are followed by a crash.

**It works** if it passes at least 5 of B1 to B6, B1 and B2 among them, and B7.

- **C. Would reality look out of place?** Draw 200 imaginary histories of 48 companies from the test economies. The
  real history should fall inside the middle 90% for at least 10 of the 12 boom numbers.
- **H1**, not looked at before: booms start from calm. The two-year gain is 3.5 to 8 times what the swings of the
  year before would suggest (5.5 in the study).
- **H2**, not looked at before: over the last year of a boom, swings grow more when it will crash, in all six
  economies together and in at least four of the six.

Twins, on the same seeds:

- **Steady news** (no bursts, all companies alike). Expected to fail B1 and B2.
- **No fluid:** money goes at once where it is deserved, with its own settings, tuned the same way. **The fluid
  earns its place** if its distance on ordinary months is smaller by at least 1 overall, and smaller in at least
  four of the six economies. No difference is expected on booms.

## Settings, fixed before the final test

Tuned on economies 520 to 522, on 60 x 60 cells. No boom was counted for any of them.

| | Fluid | Steady news | No fluid |
|---|---|---|---|
| Size of a month's news | 0.049 | 0.049 | 0.039 |
| Bursts (`burst`, `lasting`) | 0.10, 0.98 | none | 0.11, 0.975 |
| Difference between companies (`spread`) | 0.06 | 0 | 0.15 |
| Following the market (`sway`) | 0.22 | 0.22 | 0.20 |
| Pull back each month (`back`) | 0.002 | 0.002 | 0.002 |
| Credit | 0 | 0 | 0 |
| Fluid time in a month (`pace`) | 7 | 7 | - |
| Distance on ordinary months (521, 522) | 9.7 | not tuned | 14.7 |
| Settings tried on 521 and 522 | 6 | - | 80 |

**There is no credit in this version.** More credit made ordinary months less real, so tuning removed it. What
credit does for the economy has to be measured again, separately.

**Claude's guess, before running:** B1, B2, B4, B6 and B7 pass, B3 is the one most likely to fail, because of the pull
back. Steady news fails B1 and B2. The fluid beats the version without it on ordinary months.

**Grid check:** economies 700 and 701 again on 115 x 115 cells. The grid is fine enough if the distance on ordinary
months moves by less than 2 and no pass mark among B1, B2 and B7 changes for those two together.

## Outcome (economies 700 to 705, run once, 2026-12-25)

**It does not work yet.** Eight of the ten marks pass, but B1 and B2 had to pass and both fail: too few booms crash.

| | Real data, same code | Mark | Fluid | Steady news | No fluid |
|---|---|---|---|---|---|
| **B1** Crash after +100% | 58% | 40-70% | **27%, fails** | 19%, fails | 33%, fails |
| **B2** Crash after +50% | 25% | 14-45% | 19% | 14%, fails | 21% |
| **B2** Crash after +150% | 81% | 60-90% | **39%, fails** | 30%, fails | 44%, fails |
| **B3** Booms that do not crash, two years later | +42% | at least +20% | +37%, passes | +31%, passes | +34%, passes |
| **B4** Average after a boom | -6% | -20% to +20% | +19.9%, barely passes | +19.8%, passes | +15%, passes |
| **B5** High point of booms that crash | 5.2 months, +27% | 2.5-9 months, 15-45% | 5.4 months, +27%, passes | passes | passes |
| **B6** Crashes with a month of -20% | 72% | at least 60% | 64%, passes | 71%, passes | 70%, passes |
| **B7** Doublings among two-year spans | 3.1% | 1-4% | 3.5%, passes | 3.8%, passes | 2.0%, passes |
| **B8** Moments followed by a crash | 12% | 10-18% | 13%, passes | 12%, passes | 11%, passes |
| **H1** Calm before the boom | 5.5 in the study | 3.5-8 | 5.0, passes | passes | passes |
| **H2** Swings grow more before a crash | - | together, and 4 of 6 | 4 of 6, passes | fails | 4 of 6, passes |
| **C** Real numbers that would not look out of place | | 10 of 12 | **8, fails** | 6 | 5 |

- **The fluid earns its place on ordinary months.** Its distance is 10.0 against 15.0 without a fluid, and it is
  smaller in all six economies. What it adds is lateness: the link between one month and the next is 0.066 with it,
  0.003 without, 0.059 in real life.
- **It does not help with booms.** Without it, slightly more booms crash (33% against 27%).
- **Bursts of news and differences between companies matter**: with steady news, still fewer booms crash.
- **The grid is fine enough.** On 115 x 115 cells, economies 700 and 701 give a distance of 9.3 (9.4 on 80 x 80), and
  B1, B2 and B7 do not change. The average after a boom (B4) is just above its limit for those two on both grids.
- **The guess was wrong** on B1 and B2, which failed, and on B3, which passed.

### Why too few booms crash (looked at afterwards, so these are leads, not results)

| Doublings | Real (43) | Fluid (1042) |
|---|---|---|
| Crash of the share alone, market left out | 40% | 20% |
| Share of the market two years later (log) | -0.16 | -0.06 |
| Monthly swings, before and after the boom | 0.053, then 0.063 | 0.062, then 0.057 |

- **Real booms come in groups:** 8 of the 43 start in 1967-68 and 6 in 1980. A simulated company booms alone.
- **Real industries share news.** With the market taken out, 16% of pairs of industries move together clearly
  (correlation above 0.2). In the simulation it is 1%. The tuning never measured this, so it could not see it.
- **Real swings grow after a boom**, simulated ones shrink.
- 43 real booms in a few groups are few independent cases, so the real 58% is itself uncertain.

**Next idea** (*Claude's*): companies close to each other in the fluid get part of their news together, by the amount
measured on ordinary months. Whether that makes more booms crash is not known. The marks have now been seen, so a second
version needs new economies, and passing would be weaker evidence than passing the first time.

# Second version: shared news and storms (2026-12-25)

The owner said yes to shared news ("Yes, build it"). The exact rules are Claude's.

**What real industries share**, measured on ordinary months with the market taken out, and what the first version had:

| | Real | First version |
|---|---|---|
| Spread of the correlation between two industries | 0.17 | 0.05 |
| Correlation between the *sizes* of their months | 0.17 | 0.00 |
| Link between a stormy month and the size of the market's move | 0.51 | about 0.08 |

**New rules**

- **Families:** a company has part of its news in common with others like it (`kin`, `reach`).
- **Storms:** everybody's news gets bigger when the market swings or has just swung (`storm`, `now`), and at times of
  its own (`gust`). The owner did not ask for this one; the data did.
- **Families are scattered over the map.** With families side by side, a whole neighbourhood wants money at once, it
  has to come from far, and real correlations are never reached (distance 25.6 at best, against 13.8). So being close
  in this fluid means competing for the same money, not being in the same business. That reading is Claude's.

Seven measures of what companies share were added to the 17 for tuning (`shared`), so distances below do not compare
with those above. No boom was counted for this version while tuning.

| | Fluid | No fluid |
|---|---|---|
| Size of news | 0.040 | 0.034 |
| Bursts (`burst`, `lasting`) | 0.07, 0.965 | 0.07, 0.965 |
| `spread`, `sway`, `back` | 0.20, 0.22, 0.002 | 0.22, 0.22, 0.002 |
| Families (`kin`, `reach`) | 0.55, 3.5, scattered | 0.35, 3.5, side by side |
| Storms (`storm`, `now`, `gust`) | 0.5, 0.5, 0.22 | 0.5, 0.55, 0.25 |
| Tails (`thin`) | 8 | 8 |
| Credit, `pace` | 0, 8 | 0, - |
| Distance on 521 and 522 | 11.5 | 17.2 |
| Settings tried | 16 | 330 |

(Without a fluid, companies do not compete for nearby money, so scattering them changes little: 18.2 at best.)

## Rules for the second test, written before it runs

- **Same marks as the first test**, none moved: B1 to B8, C, H1, H2, and the same definition of "it works".
- **New economies: 800 to 805**, once, on 80 x 80 cells. Grid check on 800 and 801 at 115 x 115, same rule as before.
- **Weaker evidence than a first pass:** the marks were known when these rules were chosen.
- **The fluid earns its place** by the same rule as before, on all 24 measures.
- To see which new rule matters, the version without a fluid is also run without storms, and without families.

**Claude's guess, before running:** more booms crash than before. B1 passes narrowly. B2 still fails, because crashes
after +150% stay under 60%. So it still does not "work". The fluid beats the version without it on ordinary months.

## Outcome of the second test (economies 800 to 805, run once, 2026-12-25)

**It still does not work.** The same two marks fail. Shared news and storms make months real, not booms.

| | Real data | Mark | Fluid | No fluid | ... no storms | ... no families |
|---|---|---|---|---|---|---|
| **B1** Crash after +100% | 58% | 40-70% | **30%, fails** | 31%, fails | 27%, fails | 32%, fails |
| **B2** Crash after +150% | 81% | 60-90% | **38%, fails** | 35%, fails | 33%, fails | 34%, fails |
| **B4** Average after a boom | -6% | -20% to +20% | +13%, passes | +12% | +16% | +8% |
| Other marks | | | all pass | H2 fails | H2 fails | H2 fails |
| **C** Real numbers not out of place | | 10 of 12 | **5, fails** | 4 | 6 | 4 |
| Distance on ordinary months | | | 13.4 | 19.8 | 49.1 | 28.6 |

- **The fluid earns its place** on ordinary months again: closer than the version without it in all six economies.
- **The guess was half right:** more booms crash than before (30% against 27%), but B1 does not pass.
- **The grid check was not run.** It could only have confirmed a failure.

# Third version: the crowd (2026-12-25)

The owner: *"keep improving the model to become great realistically"*. The method is Claude's.

**What was missing**, found on real months while the second test was running, before its result was known. Link between
a share's change over some time and its change over the same time after:

| | Real | Second version |
|---|---|---|
| 12 months | +0.08 | -0.03 |
| 36 months | -0.10 | -0.01 |
| 60 months | -0.23 | -0.02 |

Real industries overshoot: what rises goes on rising for a year, then gives some back over the next ones. In the
model, what rose stayed up. Real industries also change how they follow the market: the link between one five-year
window and another fifteen years later is 0.27, against about 0.68.

**New rules**

- **The crowd** (`crowd`, `fill`): money draws money. A company above its usual money pulls harder than it deserves.
  The crowd takes months to come, and leaves as the new level becomes usual (`memory`).
- **Changing ways** (`fickle`): how a company follows the market drifts over the years.

**A warning:** a five-year rise followed by a fall is a cousin of a boom and a crash. So these measures are less far
from what is tested than the others were.

Seven measures of turns and lasting market links were added (`turns`), so there are 31. On those, tuning went from 28.0 (second version,
fluid) and 33.6 (no fluid) to:

| | Fluid | No fluid |
|---|---|---|
| Size of news; bursts | 0.038; 0.07, 0.97 | 0.034; 0.06, 0.965 |
| `spread`, `sway`, `back`, `memory` | 0.22, 0.33, 0.009, 48 | 0.22, 0.30, 0.008, 42 |
| Families (`kin`, `reach`, scattered) | 0.57, 3.5 | 0.65, 3.5 |
| Storms (`storm`, `now`, `gust`); `thin` | 0.4, 0.2, 0.23; 12 | 0.4, 0.2, 0.23; 14 |
| Crowd (`crowd`, `fill`); `fickle` | 0.20, 24; 130 | 0.20, 12; 130 |
| Credit, `pace` | 0, 14 | 0, - |
| Distance on 521 and 522 | 18.1 | 17.2 |
| Settings tried with the crowd | 8 | 280 |

**The crowd takes over most of the fluid's job.** Both make money late, so with a crowd the version without a fluid is as close
to real months as the one with it.

## Rules for the third test, written before it runs

- **Same marks, none moved**, same definitions. New economies: 900 to 905, once, on 80 x 80 cells.
- Also run without a fluid: the same without the crowd (`crowd` 0), to see what the crowd does.
- **Third try at the same marks.** They are known, and the new measures are cousins of them. If it passes, it means
  "these rules can produce real booms", not "they predicted them".
- The grid check (900 and 901 at 115 x 115) is run only if it works, because only then can it change the verdict.

**Claude's guess, before running:** closer, but still not there. Between 33% and 40% of doublings crash, so B1 just fails, and
B2 fails. The average after a boom comes near zero. On ordinary months the fluid no longer beats the version without it by 1.

## Outcome of the third test (economies 900 to 905, run once, 2026-12-25)

**It still does not work, and the crowd does not help booms.** The same two marks fail for the third time.

| | Real data | Mark | Fluid | No fluid | No fluid, no crowd |
|---|---|---|---|---|---|
| **B1** Crash after +100% | 58% | 40-70% | **30%, fails** | 32%, fails | 36%, fails |
| **B2** Crash after +150% | 81% | 60-90% | **44%, fails** | 44%, fails | 51%, fails |
| **B4** Average after a boom | -6% | -20% to +20% | +18%, passes | +15%, passes | +9%, passes |
| Other marks | | | all pass | all pass | all pass |
| **C** Real numbers not out of place | | 10 of 12 | **8, fails** | 7 | 6 |
| Distance on ordinary months | | | 17.5 | 21.4 | 29.1 |

- **The fluid earns its place on ordinary months for the third time**: closer in five of the six economies, although the
  crowd also makes money late. It was not better on the economies used for tuning (18.1 against 17.2, after 8 tries
  against 280), so part of the other version's result there was luck of the search.
- **The guess was right on the verdict only.** It said 33% to 40% crashes, an average near zero, and no clear win for the fluid.
- The grid check was not run, as the rules say.

## What three failures say

**Being right about ordinary months is not enough.** Three versions, each closer to real months in new ways, all give 27% to
30%. Looked at afterwards, on the third version:

| Doublings | Real (43) | Fluid (970) |
|---|---|---|
| Crash, before 1970 | 57% | 43% |
| Crash, from 1970 | 59% | **13%** |
| Crash of the share alone, market left out | 40% | 9% |
| Share two years later (log), and how much that varies | -0.16, 0.39 | -0.01, 0.27 |
| Monthly swings, before and after | 0.053, 0.063 | 0.051, 0.046 |

- **The real number is solid.** Redrawing whole boom episodes instead of single booms gives 47% to 72%.
- **Something happens to the company that boomed.** Its share falls and gets wilder afterwards. In ordinary months this is
  invisible, because booms are 3% of the data. No tuning on ordinary months can find it.
- **Real storms are bunched in a few eras.** Rises of the share above 0.5 (log, two years) are 8.8% of 1997-2003 and
  0.1% of 1940-1954. In the model, 2.5% and 1.3%: its own storms (`gust`) come at random dates.
- The modern era of the model is not too calm on average: its monthly swings match, except in 1997-2003.

**Next idea, needs the owner** (*Claude's*): let the model learn from half of the real booms. Fit what happens to a
company after a boom on the 21 doublings before 1970, then judge once on the 22 from 1970 on. That drops the rule that
tuning never sees a boom, so the owner decides. The later booms have been counted here already, so it is not a blind test.

# Fourth version: learning from the booms before 1970 (2026-12-25)

The owner said yes ("Yes, learn from half"). So tuning may now see what followed the rises that ended before January
1970, and nothing that followed later ones. (It also still sees ordinary months of the whole period, as before.)

**What followed a rise before 1970**

| A share's rise over two years (log) | Next two years, real | Third version |
|---|---|---|
| 0.35 to 0.5 | 0.00 | -0.01 |
| 0.5 to 0.7 | -0.11 | -0.03 |
| over 0.7 | -0.25 | -0.11 |
| Swings after a rise over 0.7, against during it | x 1.13 | x 0.80 |

- **What rose falls harder when the market falls.** In a month when the market loses 5% or more, a share that had risen
  loses about 1.3% more than its usual link with the market explains. When the market rises, it gains nothing extra.
- **Most early crashes had help from the market.** Of the 21 doublings, 12 crashed. Counting the share alone, without
  the market, only 4 did.

**New rules** (*Claude's*), for a company whose money changed by more than `limit` in two years:

- **Money drifts out again** (`fade`): each month the company loses part of the rise beyond the limit.
- **Money flees when the market falls** (`fear`): it then loses more, in proportion to the market's fall.
- **News stays big** (`fright`): after a big rise or a big fall. Tuning hardly used this one.

**Settings, fixed before the test.** Tuned on economies 521 and 522, on the 31 ordinary measures plus 10 measures of what
followed early rises (`after`), among them how many early booms crashed.

| | Fluid | No fluid |
|---|---|---|
| Size of news; bursts | 0.0355; 0.05, 0.984 | 0.0311; 0.050, 0.980 |
| `spread`, `sway`, `back`, `memory` | 0.22, 0.32, 0.010, 45 | 0.22, 0.318, 0.0082, 39 |
| Families (`kin`, `reach`, scattered) | 0.55, 3.5 | 0.61, 3.5 |
| Storms (`storm`, `now`, `gust`); `thin` | 0.4, 0.13, 0.236; 14 | 0.4, 0.143, 0.236; 15 |
| Crowd (`crowd`, `fill`); `fickle` | 0.26, 24; 120 | 0.24, 12; 118 |
| After a boom (`limit`, `fade`, `fear`, `fright`) | 0.5, 0.02, 3, 0.35 | 0.5, 0.0175, 2.9, 0 |
| Credit, `pace` | 0, 14 | 0, - |
| Distance: ordinary months + early booms | 17.0 + 8.2 | 15.2 + 6.8 |
| Early doublings that crash (real 57%) | 48% | 51% |
| Settings tried | 7 | about 900 |

## Rules for the fourth test, written before it runs

- **Judged only on booms from January 1970 on**, in new economies 1000 to 1005, once, on 80 x 80 cells.
- **Same marks, none moved**, same definitions of "it works" and of "the fluid earns its place" (31 ordinary measures).
- Also run: no fluid, and no fluid without the three new rules, to see what they do.
- The numbers for the whole period are shown too, but do not count.
- The grid check (1000 and 1001 at 115 x 115) is run only if it works.
- **Not a blind test:** the later booms were already counted in the first three tests. 59% of the 22 crash.

**Claude's guess, before running:** it still fails. About 25% of later doublings crash (13% in the third version), so B1 and B2
fail. The rules learned on early booms mostly work through falling markets, and the market fell less after 1970. The
fluid does not beat the version without it by 1 on ordinary months.

## Outcome of the fourth test (economies 1000 to 1005, run once, 2026-12-25)

**It fails, and by more than guessed.** Learning from early booms does not teach the later ones.

| Booms from 1970 | Real (22) | Mark | Fluid (403) | No fluid (305) | No fluid, no new rules (318) |
|---|---|---|---|---|---|
| **B1** Crash after +100% | 59% | 40-70% | **16%, fails** | 16%, fails | 14%, fails |
| **B2** Crash after +50% | 21% | 14-45% | **11%, fails** | 12%, fails | 12%, fails |
| **B2** Crash after +150% | 70% | 60-90% | **18%, fails** | 24%, fails | 15%, fails |
| **B3** No crash, two years later | +57% | at least +20% | +28%, passes | +29%, passes | +32%, passes |
| **B4** Average after a boom | -1% | -20% to +20% | just under +20%, passes | +21%, fails | +25%, fails |
| **B6** Crashes with a month of -20% | 69% | at least 60% | 49%, fails | 54%, fails | 54%, fails |
| **B8** Moments followed by a crash | 11% | 10-18% | 9%, fails | 9%, fails | 9%, fails |
| **H2** Swings grow more before a crash | yes | together, and 4 of 6 | 3 of 6, fails | passes | fails |
| B5, B7, H1 | | | pass | pass | pass |
| **C** Real numbers not out of place | | 10 of 12 | 6, fails | 5 | 5 |
| Distance on ordinary months | | | 18.9 | 23.3 | 23.0 |

Over the whole period, which does not count: 31% of doublings crash (real 58%), as in the third version, and B1 and B2 fail.

- **The fluid earns its place on ordinary months for the fourth time**: closer in five of six economies. As in the third
  test, it had looked worse than the other version on the economies used for tuning.
- **The guess was right on the verdict**, too high on the crashes (25%), and wrong on the fluid.

## Two kinds of booms (looked at afterwards)

| Doublings | Early, real (21) | Early, fluid | Late, real (22) | Late, fluid |
|---|---|---|---|---|
| Crash | 57% | 45% | 59% | 16% |
| Crash of the share alone, market left out | 19% | 13% | **59%** | 8% |
| Share two years later (log) | -0.09 | -0.08 | **-0.23** | -0.03 |
| Monthly swings, before and after | 0.048, 0.050 | 0.046, 0.049 | 0.057, 0.077 | 0.052, 0.046 |

- **Early booms look right.** The model learned from them, so this shows that it can, not that it predicts.
- **Late booms are another kind.** Before 1970, companies crashed mostly when the whole market fell. After, all 13 that
  crashed also collapsed against the market.
- **Which ones?** Seven of those 13 are raw materials (oil and gold in 1980, steel and mines in 2007, coal in 2008, mines
  and coal in 2010) and three are computers (software, hardware and chips in 1999). In both cases something outside the
  company, a price or a new technology, rose for a whole group and then turned. Nothing in the model does that.
- This is a reading of 22 cases, after the fact. It is a lead, not a result.

**Where this leaves the project.** All 43 real booms have now been looked at, so none is left to judge a new rule fairly
up to March 2014. The downloaded data goes on after that date. Those later months have not been looked at, and are the
last fresh test in this data.

# Fifth version: the whole gain counts (2026-12-26)

The owner: *"Keep improving"*. All 43 real booms up to March 2014 have been looked at, so this version learns from all of
them. It is judged on the months after that. The method and the rules are Claude's.

**First idea, failed: waves from outside** (`wave`, `swell`). Now and then a price or a technology lifts a family of
companies, then goes back. It fits no better with it (33.7) than without (32.8), and worse with bigger waves. It is off.

**What the real data showed instead.** What follows a rise depends on what the market did *during* the rise:

| Share up by 0.5 or more (log) in two years, while the market... | Real: next two years | Collapses alone | Fourth version |
|---|---|---|---|
| rose by 0.3 or more | **-0.25** | **37%** | -0.06, 11% |
| fell | 0.00 | 14% | -0.16, 23% |

It holds before 1970 on its own too (-0.23 against -0.01). So what makes a boom dangerous is not that a company beats the
others, but how much its money grew in total. The fourth version had this backwards: it only looked at the share.

**New rule** (`seen`): the market's rise counts in a company's rise, but never for more than the rise of the share itself.
Beyond the limit, money flees when the market falls (`fear`) and news gets bigger (`fright`). The slow drift out (`fade`) is no
longer needed and is off.

**Settings, fixed before the test.** Tuned on economies 521 to 523 (521 and 522 with the fluid), on the 31 ordinary measures plus 19 measures
of what followed rises up to March 2012 (`WHOLE`).

| | Fluid | No fluid |
|---|---|---|
| Size of news; bursts | 0.034; 0.045, 0.975 | 0.0322; 0.0488, 0.9744 |
| `spread`, `sway`, `back`, `memory` | 0.19, 0.30, 0.0105, 55 | 0.201, 0.294, 0.0099, 50 |
| Families (`kin`, `reach`, scattered) | 0.57, 3.5 | 0.573, 3.5 |
| Storms (`storm`, `now`, `gust`); `thin` | 0.36, 0.12, 0.24; 20 | 0.373, 0.12, 0.253; 19 |
| Crowd (`crowd`, `fill`); `fickle` | 0.42, 26; 135 | 0.48, 18.6; 128 |
| After a boom (`limit`, `fear`, `fright`, `seen`) | 0.42, 3.2, 1.0, 0.75 | 0.478, 2.55, 0.98, 0.83 |
| Credit, `pace` | 0, 14 | 0, - |
| Distance: ordinary months + booms | 16.5 + 16.0 | about 15 + 17 (on economies 530 to 535) |
| The same, if only the share counts (`seen` 0) | not run | 25 + 32 |
| Settings tried with this rule | 6 | about 2300 |

## Rules for the last test, written before it runs

**Data:** April 2014 to October 2026, never looked at. A boom counts if its two years after end in those months. Only the
whole market's path is given to the model, as in every test. New economies 1100 to 1105, once, on 80 x 80 cells.

**1. Can it?** The marks B1 to B8, H1, H2 and "it works", none moved, on the months up to March 2014. The model learned from
those booms, so passing means "these rules can make real booms and crashes", nothing more.

**2. Does it predict?** On the new months. There may be few real booms, so the marks would be noise. Instead, all three of:

- **P1.** Reality would not look out of place: at least 10 of the 12 boom numbers are inside the middle 90% of 200
  imaginary histories of 48 companies (10 of those that exist, if some do not), "crash after +100%" among them.
- **P2.** Its chances are better than the fourth version's. Each real boom of +50%, +100% and +150% crashed or not; each
  model gives the chance. The smaller average square miss wins (`brier`), with the fluid in both.
- **P3.** The finding itself holds in the new data: a share that rose by 0.5 while the market rose by 0.3 then loses at
  least 0.10 on average, and does worse than one that rose while the market fell (if there are any).

**3. Does the fluid earn its place?** Same rule as before, on ordinary months up to March 2014.

**Claude's guess, before running:** it works on the old months, with B2 the closest call (about 62% crash after +150%, for a mark
of 60%). P2 and P3 pass. P1 is a coin toss. The fluid and the version without it are within 1 of each other on ordinary months.

## Outcome of the last test (economies 1100 to 1105, run once, 2026-12-26)

**1. Can it? Yes, for the first time.** On the months up to March 2014, all ten marks pass.

| | Real | Mark | Fluid | Fourth version, fluid | No fluid |
|---|---|---|---|---|---|
| **B1** Crash after +100% | 58% | 40-70% | **46%, passes** | 34%, fails | 39.8%, fails |
| **B2** Crash after +50% | 25% | 14-45% | **25%, passes** | 20% | 23% |
| **B2** Crash after +150% | 81% | 60-90% | **60.3%, barely passes** | 43%, fails | 53%, fails |
| **B3** No crash, two years later | +42% | at least +20% | +23%, passes | +29% | +26% |
| **B4** Average after a boom | -6% | -20% to +20% | -1%, passes | +10% | +5% |
| B5 to B8, H1, H2 | | | all pass | all pass | all pass |

The model learned from these booms, so it shows that the rules can make real booms and crashes. It does not show that they predict.
It still makes too few crashes, and it passes one mark by a hair.

**2. Does it predict? No: one of the three rules passes, and all three had to.** April 2014 to October 2026 had 17 real booms of
+50% (2 crashed), 7 doublings (1 crashed) and 3 booms of +150% (1 crashed).

- **P1 passes.** 11 of the 12 real numbers would not look out of place (9 for the fourth version). Real booms of +50% were rarer.
- **P2 fails.** The fourth version's chances were a little better (0.124 against 0.143). It says that few booms crash, and few did. The
  old real rates (25%, 58%, 81%) would have done worse than both (0.208).
- **P3 fails.** After a rise in a rising market, shares did fall as expected (-0.21, model -0.22). But they fell more after a rise
  in a falling market (-0.38), and the rule said less.

**This is little evidence either way.** One crash in seven has an 18% chance in the fifth version, 73% in the fourth, and 2% at
the old real rate: these 12 years were unusually kind to booms. The falling-market side is 8 moments from two industries, steel and oil, in
2022-23.

**3. Does the fluid earn its place? No, for the first time.** On ordinary months its distance is 18.2 against 16.2 without it, and it
is closer in only one of six economies. The crowd and the whole gain now do what the fluid used to do. On booms the fluid version passes two marks
that the other just misses, but each has its own settings, so that is not a clean comparison. The version without a fluid had about 2300 tries,
the fluid 6.

**The guess** was right that it works on old months with B2 the closest call, wrong on P2, P3 and the fluid.

**How solid is the pass?** (looked at afterwards)

- **The grid is fine.** On 115 x 115 cells, economies 1100 and 1101 give the same distance (26.4) and the same crash rates.
- **The luck of the draw matters.** One economy gives 30% to 54% of crashes after +100%, and those two alone fail B1 and B2.
  Redrawing the six economies, both marks pass about half the time. For the fourth version it never happens. So the step
  forward is clear, but the pass itself is close to a coin toss.

**No fresh month is left in this data.** A new rule can now only be tested on other data, such as other countries.

## The article (published 2026-12-26)

[The blog post](https://lycoriolis.github.io/posts/econostockes-fluid-economy/) tells these results. Its five new figures come from
`experiments/fluid/export_growing_blog.py`, which simulates and fits nothing:

    uv run python -m experiments.fluid.export_growing_blog --blog ../Lycoriolis.github.io

Figure 10 measures all five versions on the same 31 ordinary measures, so its first two distances differ from the
ones above, which used 17 and 24.
