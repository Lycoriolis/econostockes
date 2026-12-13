# Consolidate the Repository Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restructure and refactor the repository (split `economy.py`, share experiment helpers,
group experiments and tests) with every run bit-identical to tag `v1.0-writeup`.

**Architecture:** An exactness harness is built first and recorded at the tag: whole-state
fingerprints of about 20 small runs, plus the quick outputs of every experiment and the printouts
of the trace scripts. Every later task moves code without changing it and proves, with that
harness, that nothing computed changed.

**Tech Stack:** Python 3.14, uv, numpy, pytest, ruff. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-12-consolidate-refactor-design.md`

## Global Constraints

- No change to any rule, any random draw or its order, any default, any output value. "Any
  changed fingerprint or any changed experiment output, however small" is a failure.
- Methods move verbatim: same name, same body, same signature.
- Every name importable from `econostockes.economy` today stays importable from there.
- A helper is merged across experiment scripts only where the bodies are equal, or equal up to a
  parameter every caller passes explicitly. Plotting code (`_plot*`) takes no merged helper.
  `check_r1_employers.py` and `splice_transport_c.py` change only their import lines.
- Output text that names old experiment paths stays unchanged. The output comparison ignores
  only wall-time and worker-count fields.
- No edits to `docs/results/`, specs or plans; their citations refer to `v1.0-writeup`.
- `src/econostockes/` stays flat apart from the new `_economy_*.py` parts.
- Fingerprints after every step; `ruff check` clean after every step; full suite (about 14 min,
  1,817 tests) alone in the background at the end of tasks 4 and 7.
- Branch `alpha/consolidate` in a worktree; merge only on the owner's word; commits carry no
  attribution trailer.

## Review Focus

1. **Object state hashed by address.** An object whose default `repr` contains `0x…` would make a
   fingerprint differ between runs of the same code. Expect the fingerprint to be equal across
   two processes. Test in Task 1: `test_fingerprint_is_stable_across_processes`.
2. **NaN in records.** NaN != NaN; a naive comparison would fail on every run with a NaN field.
   Expect NaN to hash as one fixed token. Test in Task 1: `test_nan_fields_hash_equal`.
3. **A move that silently breaks a draw.** A method moved into a part but still defined in
   `Economy` (or in two parts) resolves by base order. Expect `tests/test_economy_mixins.py` to
   fail on any duplicate, and the fingerprints to catch the rest. Covered by Task 3's checks.
4. **Process-pool workers after a move.** Worker functions are pickled by module path; a module
   that imports itself by its old path (`sys.path.insert(... parents[1])` in `founders.py`,
   `transport_c.py`, `check_r1_employers.py`, `splice_transport_c.py`) breaks one level deeper.
   Expect every moved experiment to run with `--quick --workers 2`. Test in Task 6: the output
   check runs with `--workers 2`.
5. **Tests importing other test modules.** About 40 imports such as
   `from test_survival_helpers import survival_economy` and `import test_causal_checks as tcc`
   rely on the flat folder. Expect `uv run pytest --collect-only -q` to collect the same 1,817
   tests after the move. Test in Task 7: collected count compared.

---

## File Structure

| Path | Responsibility |
|---|---|
| `tools/golden.py` | the harness: `fingerprints record|check`, `experiments record|check`, `traces record|check` |
| `tests/golden/fingerprints.json` | digests recorded at the tag (committed) |
| `tests/test_golden.py` | compares current fingerprints with the recorded ones |
| `src/econostockes/_economy_{market,labour,systems,policy,firms}.py` | the new parts of `Economy` |
| `docs/model.md` | the rules of the model (the former `economy.py` module docstring) |
| `experiments/common.py` | helpers shared by the experiment scripts |
| `experiments/{wealth,economy,money,transport}/` | the experiments, by block |
| `tests/{model,measures,money,experiments}/` | the tests, by area; shared helper modules stay importable |

---

### Task 1: Run fingerprints

**Files:**
- Create: `tools/golden.py`, `tools/__init__.py`, `tests/golden/fingerprints.json`, `tests/test_golden.py`

**Interfaces:**
- Produces: `state_digest(obj: object) -> str` (sha256 hex of an object's whole state),
  `run_digests(name: str, months: int) -> list[str]` (cumulative digest per month of economy and
  record), `CASES: dict[str, Callable[[], Economy]]`, CLI `python -m tools.golden fingerprints
  record|check`.

- [ ] **Step 1: Write the failing tests** in `tests/test_golden.py`:

```python
import json, math, subprocess, sys
from pathlib import Path
from tools.golden import CASES, run_digests, state_digest

RECORDED = json.loads(Path("tests/golden/fingerprints.json").read_text())

def test_every_case_is_recorded():
    assert set(CASES) == set(RECORDED)

def test_fingerprints_match_the_tag():
    for name, digests in RECORDED.items():
        assert run_digests(name, len(digests)) == digests, name

def test_nan_fields_hash_equal():
    assert state_digest({"x": float("nan")}) == state_digest({"x": math.nan})

def test_fingerprint_is_stable_across_processes():
    name = next(iter(CASES))
    code = f"from tools.golden import run_digests; print(run_digests({name!r}, 3)[-1])"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == run_digests(name, 3)[-1]
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/test_golden.py -q`. Expected: FAIL, `ModuleNotFoundError: tools.golden`.

- [ ] **Step 3: Implement `state_digest`** in `tools/golden.py`: a sha256 over a canonical walk of
the object. ndarray: dtype, shape and bytes, with NaN replaced by one fixed value (as
`tests/fingerprint_util.py` does); int, float, bool, str, None: type name and `repr` (float NaN as
a fixed token); dict: items sorted by `repr` of the key; list, tuple, deque: in order; set: sorted;
`np.random.Generator`: `bit_generator.state`; `Fraction`: numerator and denominator; dataclass
and any other object: its class name and its `__dict__` (and `__slots__`), walked recursively.
Objects already on the walk are hashed by their position on the walk, never by `id`. Raise
`TypeError` on any type the walk cannot reach without its address.

- [ ] **Step 4: Implement `CASES` and `run_digests`.** About 20 cases, each a function returning a
small `Economy` (300–500 agents, seed 0), built from the arm configurations the tests and
experiments already use (`tests/test_survival_helpers.py`, `tests/test_capital_helpers.py`,
`tests/test_causal_checks.py`, the experiments' `arm_config` functions). Together they switch on
every family named in spec 5.1: Wright revenue; output revenue at the defaults; income, wealth and
estate tax, welfare, deaths; co-op and state systems; money and credit rungs; several banks with a
failure and a bail-in; capital; survival plan A and B (books, types, learning, customers); public
finance; owner credit; a transport hold with market productivity; demand boost; the founders
pilot's settings (`founder_mobility` 0, stage 4c's returns row). `run_digests(name, months)` steps
the economy `months` times and after each month feeds `state_digest(economy)` and
`state_digest(record)` into one running sha256, appending its hex digest. Choose `months` per case
(24–36) so the whole file checks in under 60 s.

- [ ] **Step 5: Record at the tag.** The code under `src/` is identical at HEAD and at
`v1.0-writeup` (`git diff --quiet v1.0-writeup HEAD -- src experiments` exits 0; check it and stop
if it does not). Run `uv run python -m tools.golden fingerprints record`, which writes
`tests/golden/fingerprints.json` as `{case: [digest, ...]}`.

- [ ] **Step 6: Run the tests**

Run: `uv run pytest tests/test_golden.py -q --durations=3`. Expected: 4 passed, total under 60 s.
Also run `uv run pytest tests/test_snapshots.py tests/test_economy_mixins.py -q`: PASS.

- [ ] **Step 7: Commit**

```bash
git add tools tests/golden tests/test_golden.py
git commit -m "test: whole-state fingerprints of twenty small runs, recorded at v1.0-writeup"
```

### Task 2: Experiment outputs and trace printouts

**Files:**
- Modify: `tools/golden.py`

**Interfaces:**
- Consumes: Task 1's module.
- Produces: `EXPERIMENTS: list[tuple[str, list[str]]]` (module path, arguments),
  `TRACES: list[tuple[str, list[str]]]`, `IGNORED_KEYS: frozenset[str]`,
  `strip(obj) -> obj` (drops `IGNORED_KEYS` at any depth), CLI
  `python -m tools.golden experiments|traces record|check [--map OLD=NEW ...]`.

- [ ] **Step 1: Implement the lists.** `EXPERIMENTS` holds every command in the README results
table plus `experiments/money_smoke.py`, each with `--quick --workers 2 --out <dir>`, as module
paths (`experiments.transport_c`). `TRACES` holds the six `trace_*.py` scripts with the arguments
that read the full JSONs in `results/` (as the results documents give them). `IGNORED_KEYS`
holds only the wall-time and worker-count keys found in the outputs (list them by reading the
JSONs; name each one in a comment).

- [ ] **Step 2: Implement `record` and `check`.** `experiments record` runs each command into
`results/golden/experiments/<name>/` and keeps the JSON; `check` runs them into a temporary
folder and compares `strip(new) == strip(old)` per file, printing the first differing key path.
`traces record|check` stores and compares stdout and the exit code. `--map OLD=NEW` lets the
check run a module under its new path while comparing with the record kept under its old name
(used in Task 6).

- [ ] **Step 3: Record at the tag.** Confirm `git diff --quiet v1.0-writeup HEAD -- src
experiments` again, then run in the background, alone:
`uv run python -m tools.golden experiments record` and `... traces record`. Expected: every
command exits 0; the files exist under `results/golden/`.

- [ ] **Step 4: Check against itself.** Run `experiments check` and `traces check` once.
Expected: all equal (this proves `IGNORED_KEYS` is complete and the runs are deterministic).

- [ ] **Step 5: Commit**

```bash
git add tools/golden.py
git commit -m "test: quick outputs of every experiment and the trace printouts, recorded at v1.0-writeup"
```

### Task 3: Split `economy.py` into parts

**Files:**
- Create: `src/econostockes/_economy_market.py`, `_economy_labour.py`, `_economy_systems.py`,
  `_economy_policy.py`, `_economy_firms.py`
- Modify: `src/econostockes/economy.py`, `tests/test_economy_mixins.py`

**Interfaces:**
- Consumes: Task 1's `tests/test_golden.py`.
- Produces: classes `_MarketMixin`, `_LabourMixin`, `_SystemsMixin`, `_PolicyMixin`,
  `_FirmsMixin`, each a base of `Economy`.

- [ ] **Step 1: One part per commit, in this order: firms, policy, systems, labour, market.** For
each, move the methods listed for it in spec 5.2 verbatim into a `_<Name>Mixin` class in its
file, with the imports its bodies use and a one-line module docstring in the style of
`_economy_public.py`. Add the class to `Economy`'s bases after the existing six. Re-export from `economy.py` any module-level name a moved body needed that
was importable from `econostockes.economy` before (the import line stays, with `# noqa: F401`
where ruff asks).

- [ ] **Step 2: After each move run**

`uv run pytest tests/test_golden.py tests/test_economy_mixins.py tests/test_snapshots.py -q` and
`ruff check`. Expected: PASS, and `test_economy_mixins` lists the new part among the allowed
bases (add it to that test's list in the same commit).

- [ ] **Step 3: Commit each part**

```bash
git commit -am "refactor: <part> rules of Economy in _economy_<part>.py, moved verbatim"
```

### Task 4: The rules docstring, and the phase check

**Files:**
- Create: `docs/model.md`
- Modify: `src/econostockes/economy.py` (module docstring), `README.md` (one row: "the rules of the model")

- [ ] **Step 1: Move the module docstring** of `economy.py` (lines 1 to about 703) into
`docs/model.md` unchanged apart from a title line, and leave a docstring of at most 25 lines: one
paragraph on what `Economy` is, a pointer to `docs/model.md`, and the list of parts with one line
each (the existing "Code layout" list, extended with the five new parts).

- [ ] **Step 2: Check**

Run: `uv run pytest tests/test_golden.py tests/test_economy_mixins.py -q`, `ruff check`, and
`wc -l src/econostockes/economy.py` (expected well under 900). Then the full suite alone in the
background: `uv run pytest -q`. Expected: 1,817 passed (plus the 4 golden tests: 1,821).

- [ ] **Step 3: Commit**

```bash
git add docs/model.md src/econostockes/economy.py README.md
git commit -m "docs: the rules of the model in docs/model.md; economy.py keeps the core"
```

### Task 5: Shared experiment helpers

**Files:**
- Create: `experiments/common.py`, `tests/test_experiments_common.py`
- Modify: the experiment scripts whose helpers it replaces

**Interfaces:**
- Produces: in `experiments/common.py`, only functions found equal in two or more scripts, under
  their current names without the leading underscore (`log`, `run_pool`, `ms`, `nanmean`, ...),
  plus `add_common_args(parser: argparse.ArgumentParser) -> None` for `--quick`, `--out`,
  `--workers` where those arguments are declared identically.

- [ ] **Step 1: Find the equal copies.** For each helper name defined in two or more scripts
(`_run_one`, `_log`, `_summary`, `_ms`, `arm_config`, `_clean`, `baseline_of`, `_row`, `_same`,
`_nanmean`, `_build`, `_sizes`, and the pool set-up), compare the bodies with `ast.dump` (ignoring
docstrings). Write the groups of equal bodies into the task report; only those groups are merged.
Helpers named alike with different bodies stay local.

- [ ] **Step 2: Write the tests** in `tests/test_experiments_common.py`: one test per merged
helper with the inputs and outputs the scripts already rely on (taken from an existing test of
that helper where there is one; otherwise one call from a script's own usage).

- [ ] **Step 3: Move the helpers and point the scripts at them**, one helper per commit. Plotting
code, `check_r1_employers.py` and `splice_transport_c.py` take none.

- [ ] **Step 4: Check after each commit**

`uv run pytest tests/test_experiments_common.py -q` and `ruff check`; at the end of the task, alone
in the background: `uv run python -m tools.golden experiments check` and `... traces check`.
Expected: all equal.

- [ ] **Step 5: Commit** each helper: `git commit -am "refactor: <helper> shared in experiments/common.py"`.

### Task 6: Group the experiments

**Files:**
- Create: `experiments/{wealth,economy,money,transport}/__init__.py`
- Move: every script, per spec 5.4's table (trace scripts and one-offs with their experiment)
- Modify: imports in experiments and tests, `pyproject.toml` (the `per-file-ignores` path of
  `policy_search.py`), `tools/golden.py` (`EXPERIMENTS`, `TRACES` to the new module paths)

- [ ] **Step 1: Move with `git mv`**, then update every `from experiments.<name>` and
`experiments.<name>` string (imports, `monkeypatch` targets, `-m` commands in tools) to the new
module path. Replace each `sys.path.insert(0, ... parents[1])` / `parent` line so the script still
finds the repository root from its new depth (`parents[2]`), changing nothing else in it.

- [ ] **Step 2: Check**

`uv run pytest -q -m "not slow"` (fast), `ruff check`, then alone in the background:
`uv run python -m tools.golden experiments check --map experiments.<old>=experiments.<block>.<old> ...`
for every moved module, and `... traces check` with the same map. Expected: all equal; every
command runs with `--workers 2`.

- [ ] **Step 3: Commit**

```bash
git commit -am "refactor: experiments grouped by block (wealth, economy, money, transport)"
```

### Task 7: Group the tests

**Files:**
- Create: `tests/{model,measures,money,experiments}/`
- Move: every `tests/test_*.py` into one of them; shared modules that other tests import
  (`test_*_helpers.py`, `fingerprint_util.py`, and the test modules imported by others, such as
  `test_causal_checks.py`, `test_snapshots.py`, `test_survival_owner.py`) go to the folder of
  their area like the rest
- Modify: `pyproject.toml` (`pythonpath`)

- [ ] **Step 1: Record the count.** `uv run pytest --collect-only -q | tail -1` before moving;
write the number in the task report (expected 1,821 with Task 1's tests).

- [ ] **Step 2: Move with `git mv`** and set `pythonpath = [".", "tests", "tests/model",
"tests/measures", "tests/money", "tests/experiments"]` so `from test_survival_helpers import ...`
keeps working unchanged. Placement: `model` for the economy and its parts, graph, market,
exchange models; `measures` for metrics, flows, firms, swing, granular, transport measures and
other measurement modules; `money` for money, banks, capital, survival, public finance, owner
credit; `experiments` for `*_experiment.py`, `trace_*`, and tests of `experiments/` code.
`tests/test_golden.py` and `tests/golden/` stay at `tests/`.

- [ ] **Step 3: Check**

`uv run pytest --collect-only -q | tail -1` (expected the Step 1 count), `ruff check`, then the
full suite alone in the background: `uv run pytest -q`. Expected: all passed, same count.

- [ ] **Step 4: Commit**

```bash
git commit -am "refactor: tests grouped by area (model, measures, money, experiments)"
```

### Task 8: README

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update** the layout table (new parts, `experiments/` blocks, `tests/` areas,
`tools/`, `docs/model.md`), the results table's command column (`-m experiments.<block>.<name>`
for every row) and the running section (add `uv run pytest tests/test_golden.py` as the
one-minute exactness check, and `python -m tools.golden experiments check` as the slow one). Keep
the code-citation note as it is.

- [ ] **Step 2: Check** that every relative link in `README.md` resolves (a short script over
`](...)` targets) and that every command in the results table names an existing module
(`python -c "import importlib; importlib.import_module(...)"` for each).

- [ ] **Step 3: Commit**

```bash
git commit -am "docs: README matches the new layout"
```
