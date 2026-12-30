# Econostockes

A personal research project about one idea: capital behaves like a fluid, and a company doing well
is a depression that pulls it in.

**The model.** [`rust/capitalfluid`](docs/capital-fluid-model.md) builds the idea directly: a 2D
Navier-Stokes fluid where the fluid is capital, companies are depressions and hot spots, and credit
is a lubricant that adds no capital. It shows what the idea implies, in arbitrary units. In its
[second version](docs/company-reactions-design.md), credit is a real second fluid, companies could
overheat and catch fire, and chances close if money comes too late. Fire was
[compared with real booms and crashes](docs/real-life-booms.md), failed, and was dropped. In the
[current version](docs/growing-companies.md), companies grow and shrink for good, and the model is tuned
on ordinary months of real US industries, then tested on their booms and crashes. The fifth
version is the first to make realistic booms and crashes on the data it learned from (46% of doublings crash,
against 58% in real life), narrowly. It did not predict the following years better than the version before, and
the fluid no longer helps on ordinary months.

**The tests.** The rest of the project tests, at three scales, whether capital really flows like a
fluid into higher-return "depressions":

1. **A simulated closed economy** (stages 1 to 17): an agent-based model of households, firms,
   banks and a government on a graph of markets.
2. **US sector accounts** (stage 18): equation discovery on seventy years of Federal Reserve Z.1
   flows between eight sectors, with a Rust network simulator (`rust/fluidnet`) and a single-shot
   holdout.
3. **Individual companies** (stage 19): annual SEC 10-K filings, does a company's excess book
   return attract capital beyond its own cash flow? Single-shot holdout on unseen companies and
   later years.

At every scale the fluid law failed to beat simpler baselines; each stage report says where and
why. The company test was also too weak to rule a small effect out: its verdict is "not testable". The way of thinking is borrowed from fluid dynamics (stock, flow, potential, carrying
capacity), but every fluid term had to be measurable and able to lose.

Three rules hold in the code and the documents, with one exception named below:

- **Money is whole coins and the books balance exactly.** The experiments check the accounting
  identities over every month of a run and report any gap; money is created only where a stage
  says so, and the creation is recorded.
- **Nothing is tuned until it looks right.** Where the model disagrees with the literature or with
  its own design, the results document reports that as a finding. The exception is the
  [growing companies](docs/growing-companies.md): their rules were found by trial and error over five
  versions, the fourth was tuned on the real booms before 1970 and the fifth on all those up to 2014.
  Its pass on those same booms shows that the rules can make realistic ones, not that they predict.
- **Every experiment runs over several seeds and reports the spread.** Runs are deterministic: the
  same command at the same commit writes the same numbers.

## Where to start

| Read | For |
|---|---|
| [Blog post](https://lycoriolis.github.io/posts/econostockes-fluid-economy/) | chronological narrative write-up and interactive figures on *The Wired* |
| [docs/capital-fluid-model.md](docs/capital-fluid-model.md) | the fluid simulator: model, predictions and results |
| [docs/company-reactions-design.md](docs/company-reactions-design.md) | its second version: credit as a second fluid, and fires (since dropped) |
| [docs/real-life-booms.md](docs/real-life-booms.md) | fire against real booms and crashes: it failed |
| [docs/growing-companies.md](docs/growing-companies.md) | the current version: rules, tuning on real months, and the final test |
| [docs/writeup.md](docs/writeup.md) | the Stage 8 synthesis report: thesis, model, results, what failed, what is left |
| [docs/foundation.md](docs/foundation.md) | the thesis, the definitions and the literature map |
| [docs/roadmap.md](docs/roadmap.md) | the plan, where each stage stands and what has been learned |
| [docs/results/](docs/results) | one results document per stage, `01` to `19` (`18` Fed Z.1, `19` SEC companies, each with a decisions file) |
| [docs/fluid-audit.md](docs/fluid-audit.md) | why the fluid tests came back as they did, what the model is close to, and a proposed plan (2026-12-08; stages 4b–4d in its addendum) |
| [docs/model.md](docs/model.md) | the rules of the model |

## Layout

| Path | What it holds |
|---|---|
| `src/econostockes/` | the model: `economy.py` and its `_economy_*.py` parts, banks, money, firms, measures; `discovery/` (stage 18, Z.1 role discovery) and `companies/` (stage 19, SEC company test) |
| `rust/fluidnet/` | the batched network simulator and the synthetic company-panel generator, bound to Python with PyO3 and maturin (see its README) |
| `rust/capitalfluid/` | the capital-fluid simulator and its experiments ([model, predictions and results](docs/capital-fluid-model.md), [second version](docs/company-reactions-design.md)); figures exported by `experiments/fluid/` |
| `experiments/` | one module per results document, in four blocks: `wealth/`, `economy/`, `money/`, `transport/`; `common.py` holds what they share, and the `trace_*` scripts of documents 12 to 17 sit beside their experiments |
| `tests/` | the test suite in four areas (`model/`, `measures/`, `money/`, `experiments/`), including values pinned from the experiments; `test_golden.py` and `golden/` pin the exactness fingerprints |
| `tools/` | `golden.py`, the exactness harness: `python -m tools.golden {fingerprints,experiments,traces} {record,check}` |
| `docs/results/` | the results documents and their figures |
| `docs/superpowers/` | the design document and the task plan of each stage |
| `docs/reports/`, `docs/research_notes/` | literature reports and the notes they were written from |
| `results/` | experiment output (JSON, figures); git-ignored, regenerated by the commands below, except the frozen configs, fits and single-shot holdouts of stages 18 and 19 (`results/discovery/`, `results/companies/`), which are committed so their checksums can be verified |

## Running

Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest                # the whole suite
uv run pytest -m "not slow"  # without the statistical tests marked slow
uv run pytest tests/test_golden.py  # one-minute exactness check: the model still gives the recorded numbers
uv run python -m tools.golden experiments check  # slow (about 18 min): reruns every quick experiment and compares
ruff check                   # lint; the rules are in pyproject.toml (ruff is not a dependency)
```

Every experiment takes `--quick` for a small run that finishes in seconds to a few minutes, and
`--out` for the output folder (`results` unless given). The ones that run many arms take
`--workers`; the result does not depend on it.

The golden record of the experiments and traces (`results/golden/`) is local and git-ignored. On a
fresh clone, before a change, run `uv run python -m tools.golden experiments record` (and
`traces record`) to write it from the code as it is; after the change run the same with `check`.
`check` stops at once if the record is missing. The fingerprints (`tests/golden/fingerprints.json`)
are committed and need no record step: `pytest tests/test_golden.py` checks them.

## Experiments and results

| Document | Command (after `uv run python`) | Output in `results/` |
|---|---|---|
| [01 baselines](docs/results/01-baselines.md) | `-m experiments.wealth.baselines` | `baselines.json` |
| [02 closed economy](docs/results/02-closed-economy.md) | `-m experiments.economy.closed_economy` | `closed_economy.json` |
| [03 flows](docs/results/03-flows.md) | `-m experiments.transport.flow_measurement` | `flow_measurement.json` |
| [04 policies](docs/results/04-policies.md) | `-m experiments.economy.policies --workers 8` | `policies.json` |
| [05 regimes](docs/results/05-regimes.md) | `-m experiments.economy.regimes --workers 8` | `regimes.json` |
| [06 systems](docs/results/06-systems.md) | `-m experiments.economy.calibrate_mixed --workers 8`, then `-m experiments.economy.systems --workers 8` | `calibrate_mixed.json`, `systems.json` |
| [07 policy search](docs/results/07-policy-search.md) | `-m experiments.economy.policy_search --workers 8` | `policy_search.json` |
| [08 credit causes](docs/results/08-credit-causes.md) | `-m experiments.money.credit_causes --workers 8` | `credit_causes.json` |
| [09 several banks](docs/results/09-several-banks-a.md) | `-m experiments.money.bank_calibration cover --workers 8`, then `-m experiments.money.bank_calibration switch --workers 8`, then `-m experiments.money.several_banks --workers 8` | `bank_cover.json`, `bank_switch_cost.json`, `several_banks.json` |
| [10 capital, plan A](docs/results/10-capital-a.md) | `-m experiments.money.capital_a --workers 8`, then `-m experiments.money.capital_a_diagnostics --workers 8` | `capital_a.json`, `capital_a_diagnostics.json` |
| [11 firm survival, plan A](docs/results/11-survival-a.md) | `-m experiments.money.survival_a --workers 8`, then `-m experiments.money.survival_a_diagnostics --workers 8` | `survival_a.json`, `survival_a_diagnostics.json` |
| [12 firm survival, plan B](docs/results/12-survival-b.md) | `-m experiments.money.survival_b --workers 8` | `survival_b.json` |
| [13 public finance](docs/results/13-public-finance.md) | `-m experiments.money.public_finance --workers 8` | `public_finance.json` |
| [14 owner credit](docs/results/14-owner-credit.md) | `-m experiments.money.owner_credit --workers 8` | `owner_credit.json` |
| [15 transport](docs/results/15-transport.md) | `-m experiments.transport.transport --workers 8`, then `-m experiments.transport.transport_age` | `transport.json`, `transport_age.json` |
| [16 swing, returns, noise](docs/results/16-swing-returns-noise.md) | `-m experiments.transport.transport_c --workers 6` | `transport_c.json` |
| [17 founders](docs/results/17-founders.md) | `-m experiments.transport.founders --only pilot --workers 6` | `founders.json` |

### Stages 18 and 19

Both stages are pre-registered: rules and thresholds are calibrated on synthetic data and frozen
with a checksum before the real fit, and the holdout runs once with its inputs pinned.

```bash
# stage 18 (Fed Z.1; needs the Z.1 and FRED files in data/raw/)
uv run python -m experiments.discovery.stage0_calibrate --workers 4
uv run python -m experiments.discovery.run_fit
uv run python -m experiments.discovery.run_holdout --confirm-frozen   # once

# stage 19 (SEC; needs a contact string in data/raw/sec/USER_AGENT or $SEC_USER_AGENT)
uv run python -m experiments.companies.download_sec
uv run python -m experiments.companies.build_panel
uv run python -m experiments.companies.data_counts
uv run python -m experiments.companies.calibrate
uv run python -m experiments.companies.run_fit
uv run python -m experiments.companies.run_holdout --confirm-frozen   # once
```

The reports are [18](docs/results/18-fluid-role-discovery.md) and
[19](docs/results/19-company-fluid.md). The holdout commands refuse to run twice, so they will not
reproduce the committed outputs on a repository that already holds them.

**Code citations.** The results documents cite code by file and line (`economy.py:1764`) and
give the commands above. Both refer to the code as it was at the tag `v1.0-writeup`. That tag is not
in the repository at present, and later commits have moved code, so line numbers may be off.

`experiments/money/money_smoke.py` is a one-seed run of every money and credit arm, kept as a smoke test;
no results document is written from it.

Run them in this order. Later experiments read earlier output from the same folder for their
cross-checks: plan B checks its `books` arm against plan A's file, public finance its pooled arms
against plan B's, owner credit its first rung against public finance's, `founders` its pilot
economies against `transport_c.json`, and each diagnostics module its rows against its
experiment's.

Each results document names the command its numbers come from; from document 08 on, the commit
too. For documents 12 to 17 a trace script recomputes every quoted number from the JSON:

```bash
uv run python -m experiments.money.trace_survival_b
```

## Reading the results documents

- "a ± b" is the mean and the sample standard deviation over the seeds.
- In the later documents the steps between two arms are paired by seed: the difference is taken
  seed by seed first. A step "exceeds the seed spread" when its mean is larger than its standard
  deviation.
- Explanations are labelled **tested**, **likely**, **consistent with** or **mechanical**, so a
  measured cause is never confused with a plausible one.
- The commit history up to stage 17 was squashed into a single commit on 2026-12-13. Commit IDs
  cited in documents 08 to 17 (for example, where an experiment was committed before it ran) refer
  to that earlier history, which is no longer published. Documents 18 and 19 cite commits from
  before the history cleanup of 2026-12-19; [docs/results/commit-sha-map.md](docs/results/commit-sha-map.md)
  gives the current ones.

## License

MIT, see [LICENSE](LICENSE).
