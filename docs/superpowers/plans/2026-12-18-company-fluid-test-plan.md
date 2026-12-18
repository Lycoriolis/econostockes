# Stage 19 Company-Level Fluid Test Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test, on free SEC filings of US listed companies, whether capital flows into companies whose return on capital is above the economy's typical return, beyond their own cash, under rules frozen before the fit and scored once on a fresh holdout.

**Architecture:** A Python package `src/econostockes/companies/` turns the SEC bulk XBRL file into an annual company panel (as first reported, holdout-locked), fits a small ladder of OLS/nonlinear models with year effects, and decides pre-registered verdicts. A Rust function in `rust/fluidnet` generates synthetic panels for the calibration that fixes power and the detection floor before any real fit. Thin CLIs in `experiments/companies/` write JSON to `results/companies/`.

**Tech Stack:** Python 3.14 via `uv run`, numpy/scipy only (no pandas/statsmodels), Rust + PyO3 + maturin (`rust/fluidnet`), pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-12-18-company-fluid-test-design.md` (binding; section numbers below are the spec's).

## Global Constraints

- Branch `company-fluid-test` (from `fluid-role-discovery`). Plain commit messages, no Co-Authored-By or any trailer. Never push.
- Data: SEC bulk `companyfacts.zip` and `submissions.zip` only. Raw files in `data/raw/sec/` (gitignored), never committed.
- SEC fair access: ≤ 10 requests/second; User-Agent read from the environment variable `SEC_USER_AGENT`; the downloader refuses to run when it is unset. Never fill it from the owner's private details.
- Annual facts only: 10-K (10-K/A only when no 10-K carries the fact), duration 335–395 days, unit `USD`, taxonomy `us-gaap` (SIC/dei from submissions).
- As first reported: per company, tag and period, the value from the earliest-filed qualifying form.
- Fiscal-year label: calendar year of the period end; ends in January–May belong to the previous year.
- Sample: SIC 6000–6999 and 4900–4949 excluded; K_t−1 ≥ 10,000,000 USD; first target year 2012; fit years 2012–2022; holdout years 2023–2025 (fixed).
- Holdout split: a company is held out when `int(sha256(f"{SALT}:{cik}").hexdigest(), 16) % 100 < 20`, `SALT = "econostockes-stage19-2026-12-18"`.
- Holdout lock: the panel loader refuses holdout rows (held-out companies, or fiscal years ≥ 2023) unless `allow_holdout=True`. Only the final task passes it.
- Winsorising: 1st/99th percentile pooled over fit companies and fit years, frozen, applied to every row. Yearly median of R over fit companies only.
- One common sample for every model (spec 4.6). σ uses 2–3 previous years of R.
- Estimation: OLS (nonlinear least squares for the drag and viscosity terms) on winsorised data; comparisons on squared error of the winsorised target; MAE reported beside.
- Seeds: CV folds 19001, block permutation 19002, generator base 19003. 10 CV folds by company. 1000 permutation draws.
- c_min = 0.01 / sd(P) with sd(P) over the fit sample (winsorised).
- Before freezing, only counts, cut points and each variable's own distribution and autocorrelation (incl. base-model residual autocorrelation) may be computed. Nothing involving P together with a flow.
- Hot 4-core laptop: run the fast suite (`uv run pytest -q -m "not slow"`) alone before each code commit; heavy jobs alone in the background.
- Results JSON committed with `git add -f`; zero NaN in outputs (null with a reason); every output records `git_sha` and `design_version`.
- Report numbers as they come out; never tune.

## Review Focus

1. A company that changes its fiscal year end produces two annual periods with the same label → keep the period ending later, count the collision, never sum or drop both. (Task 2 test `test_fiscal_year_collision_keeps_later_period`.)
2. A later 10-K restates an earlier year → the earlier-filed value is kept, so no 2023+ filing changes 2012–2022 data. (Task 2 test `test_restatement_does_not_rewrite_first_report`.)
3. Holdout information leaking into fit-side statistics (cut points, yearly median, CV folds) → all computed from fit companies and fit years only; adding holdout rows leaves them unchanged. (Task 3 test `test_fit_statistics_ignore_holdout_rows`.)
4. A company in submissions with no SIC, or a CIK in companyfacts missing from submissions → excluded and counted by reason, never assigned an industry. (Task 3 test `test_missing_sic_is_excluded_and_counted`.)
5. Forchheimer with β near 0 or large |y| → g(y) stays finite and continuous, equals y at β = 0. (Task 4 test `test_forchheimer_inverse_limits`.)

---

### Task 1: SEC downloader and the decisions file

**Files:**
- Create: `src/econostockes/companies/__init__.py`, `src/econostockes/companies/sec_download.py`, `experiments/companies/__init__.py`, `experiments/companies/download_sec.py`, `tests/companies/__init__.py`, `tests/companies/test_sec_download.py`, `docs/results/19-company-fluid-decisions.md`
- Modify: `.gitignore` (ensure `data/raw/sec/` ignored)

**Interfaces:**
- Produces: `SEC_URLS: dict[str, str]` (`companyfacts`, `submissions`, the bulk URLs from spec 4.1); `download_bulk(name: str, dest_dir: pathlib.Path, *, user_agent: str | None = None, opener=urllib.request.urlopen) -> dict` returning `{"name", "url", "path", "bytes", "sha256", "downloaded_at"}` and writing it to `dest_dir / "manifest.json"` (one entry per name, replaced on re-download).

- [ ] **Step 1: Write the failing tests**

```python
def test_refuses_without_user_agent(tmp_path, monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    with pytest.raises(RuntimeError, match="SEC_USER_AGENT"):
        download_bulk("companyfacts", tmp_path, opener=fake_opener(b"zip"))

def test_sends_user_agent_and_records_manifest(tmp_path):
    seen = {}
    rec = download_bulk("submissions", tmp_path, user_agent="Org admin@example.org",
                        opener=fake_opener(b"abc", seen))
    assert seen["User-Agent"] == "Org admin@example.org"
    assert rec["sha256"] == "sha256:" + hashlib.sha256(b"abc").hexdigest()
    assert json.loads((tmp_path / "manifest.json").read_text())["submissions"]["bytes"] == 3

def test_partial_download_leaves_no_file(tmp_path):
    with pytest.raises(OSError):
        download_bulk("companyfacts", tmp_path, user_agent="x y@z.org", opener=failing_opener())
    assert not any(tmp_path.glob("companyfacts*"))
```

- [ ] **Step 2: Run** `uv run pytest tests/companies/test_sec_download.py -q` — expected: FAIL (module missing).
- [ ] **Step 3: Implement `download_bulk`** — stream to `<name>.zip.part`, rename atomically on success, Accept-Encoding `gzip, deflate`, one request per file. Reuse the `"sha256:"` prefix format of `econostockes.discovery.holdout.sha256_file`. CLI `experiments/companies/download_sec.py` downloads both files into `data/raw/sec/`.
- [ ] **Step 4: Run** the tests — expected: PASS. Run `uv run ruff check src/econostockes/companies experiments/companies tests/companies`.
- [ ] **Step 5: Create `docs/results/19-company-fluid-decisions.md`** with the decisions table of spec §9 and an empty "Rulings" section; every later task appends to it.
- [ ] **Step 6: Commit** — `git add` the files above; message `companies: SEC bulk downloader (User-Agent from SEC_USER_AGENT) and the Stage 19 decisions file`.

The real download is not part of this task. It runs at the start of Task 3, once the owner has set `SEC_USER_AGENT`.

---

### Task 2: As-first-reported annual facts

**Files:**
- Create: `src/econostockes/companies/facts.py`, `tests/companies/test_facts.py`, `tests/companies/fixtures/` (small hand-built companyfacts JSON files)

**Interfaces:**
- Consumes: nothing from Task 1 at runtime (reads a zip path).
- Produces:
  - `TAGS: dict[str, tuple[str, ...]]` — logical name → us-gaap tags in fallback order, exactly as spec 4.3: `assets`, `cfi`, `cfo`, `cff`, `cfi_cont`, `cfo_cont`, `cff_cont`, `fx` (2018+ tag then pre-2018 tag), `dcash` (2018+ then pre-2018), `op_income`, `revenues_for_oi` (`Revenues`), `costs_and_expenses`, `ltd_noncurrent`, `debt_current`, `ltd`, `short_term_borrowings`, `cash`, `revenue` (5 tags in spec order).
  - `fiscal_year_label(end: datetime.date) -> int`.
  - `annual_facts(company_json: dict) -> dict[str, dict[int, Fact]]` — per logical name, fiscal year → `Fact(value: float, tag: str, end: date, filed: date, form: str, continuing_fallback: bool)`; durations for flow tags, instants (fiscal-year end) for stock tags.
  - `extract_all(zip_path, *, ciks: set[int] | None = None) -> FactTable` streaming zip members one at a time; `FactTable` holds numpy arrays (`cik`, `fy`, one float column per logical name with NaN for missing, `tag_used` codes, `collisions` count) and `save(path)` / `FactTable.load(path)` to `.npz`.

- [ ] **Step 1: Write the failing tests**

```python
def test_fiscal_year_label():
    assert fiscal_year_label(date(2022, 12, 31)) == 2022
    assert fiscal_year_label(date(2023, 1, 28)) == 2022     # January end -> previous year
    assert fiscal_year_label(date(2023, 5, 31)) == 2022
    assert fiscal_year_label(date(2023, 6, 30)) == 2023

def test_restatement_does_not_rewrite_first_report():
    f = annual_facts(load_fixture("restated.json"))   # FY2020 assets 100 in 10-K filed 2021, 90 in 10-K filed 2022
    assert f["assets"][2020].value == 100.0

def test_quarterly_and_ytd_durations_are_ignored():
    f = annual_facts(load_fixture("quarterly.json"))   # only 91- and 273-day facts for cff
    assert 2021 not in f["cff"]

def test_tag_fallback_order_and_flag():
    f = annual_facts(load_fixture("continuing_only.json"))
    assert f["cff"][2019].continuing_fallback is True

def test_fiscal_year_collision_keeps_later_period():
    f = annual_facts(load_fixture("fy_change.json"))   # two annual periods labelled 2018
    assert f["assets"][2018].end == date(2018, 12, 31)

def test_10ka_used_only_when_no_10k():
    f = annual_facts(load_fixture("amended.json"))
    assert f["op_income"][2017].form == "10-K"
    assert f["revenue"][2017].form == "10-K/A"

def test_non_usd_units_are_ignored(): ...   # a fact only in EUR is missing
```

- [ ] **Step 2: Run** `uv run pytest tests/companies/test_facts.py -q` — FAIL.
- [ ] **Step 3: Implement** `facts.py`. A fact qualifies when its form is 10-K or 10-K/A, unit `USD`, and (flows) its start–end span is 335–395 days or (stocks) it is an instant equal to a qualifying annual period end of the same company. Among qualifying facts for one (tag, period end), take the earliest `filed`; 10-K/A only if no 10-K exists. Within a logical name, the first tag in fallback order that has the fiscal year wins. `extract_all` must never extract the zip to disk and must keep only `TAGS` tags in memory.
- [ ] **Step 4: Run** the tests — PASS; ruff clean.
- [ ] **Step 5: Commit** — `companies: as-first-reported annual XBRL facts with tag fallbacks and fiscal-year labels`.

---

### Task 3: The company panel, holdout lock and data-quality counts

**Files:**
- Create: `src/econostockes/companies/panel.py`, `src/econostockes/companies/design.py`, `experiments/companies/build_panel.py`, `experiments/companies/data_counts.py`, `tests/companies/test_panel.py`
- Generated: `data/interim/sec/facts.npz` (gitignored), `results/companies/data_counts.json` (committed with `-f`)

**Interfaces:**
- Consumes: `FactTable` (Task 2); `download_bulk` CLI output (Task 1).
- Produces:
  - `design.py` constants: `DESIGN_VERSION = "stage19-1"`, `SALT`, `HOLDOUT_SHARE = 20`, `FIRST_TARGET_YEAR = 2012`, `FIT_YEARS = range(2012, 2023)`, `HOLDOUT_YEARS = range(2023, 2026)`, `MIN_ASSETS = 10_000_000`, `EXCLUDED_SIC = ((6000, 6999), (4900, 4949))`, `WINSOR = (0.01, 0.99)`, `SEEDS = {"cv": 19001, "perm": 19002, "gen": 19003}`, `N_FOLDS = 10`, `N_PERM = 1000`, `EFFECT_PER_SD = 0.01`.
  - `is_holdout_company(cik: int) -> bool`.
  - `CompanyPanel` (frozen dataclass of aligned numpy arrays, one row per company-year): `cik`, `fy`, `sic`, `K_prev`, `I`, `S`, `J`, `R`, `R_prev`, `P_prev`, `I_prev`, `S_prev`, `sigma_prev`, `log_K_prev`, `leverage_prev`, `cash_prev`, `sales_growth_prev`, `dK` (ΔK/K_t−1), `identity_residual`, `identity_ok`, `continuing_fallback`, `is_fit` (bool), `holdout_set` (`""`, `"A"`, `"B"`, `"C"`), plus `common` (bool mask, spec 4.6) and `cut_points: dict`.
  - `load_company_panel(facts_path, submissions_path, *, allow_holdout: bool = False) -> CompanyPanel` — raises `RuntimeError("holdout")` if any held-out company or fiscal year ≥ 2023 would be returned and `allow_holdout` is False; when False those rows are dropped **before** any statistic is computed.
  - `fit_statistics(panel) -> dict` — winsor cut points and yearly medians from fit rows only.

- [ ] **Step 1: Write the failing tests** (synthetic `FactTable`s built in the test)

```python
def test_holdout_split_is_stable_and_about_20pct():
    flags = [is_holdout_company(c) for c in range(1, 20001)]
    assert 0.18 < sum(flags) / len(flags) < 0.22
    assert is_holdout_company(320193) == is_holdout_company(320193)

def test_loader_refuses_holdout_without_flag(tiny_sec): ...   # rows for 2023 or a held-out CIK -> dropped; asking for them raises
def test_fit_statistics_ignore_holdout_rows(tiny_sec):
    a = fit_statistics(load_company_panel(*tiny_sec))
    b = fit_statistics(load_company_panel(*tiny_sec, allow_holdout=True))
    assert a == b
def test_ratios_use_lagged_assets(tiny_sec): ...   # I = -CFI_t / K_{t-1}, R = OI_t / K_{t-1}
def test_identity_residual(tiny_sec): ...          # S + J - I + FX - dCash/K_{t-1} == 0 on a consistent company
def test_operating_income_fallback(tiny_sec): ...  # Revenues - CostsAndExpenses when OperatingIncomeLoss missing
def test_missing_sic_is_excluded_and_counted(tiny_sec): ...
def test_exclusions_and_min_assets(tiny_sec): ... # SIC 6021 and 4911 out, 4955 in; K_{t-1} = 9.9e6 out
def test_sigma_uses_two_or_three_years(tiny_sec): ...
def test_common_mask_requires_every_predictor(tiny_sec): ...
def test_holdout_sets(tiny_sec): ...              # A = held-out CIK & fy<=2022, B = fit CIK & fy>=2023, C = both
```

- [ ] **Step 2: Run** `uv run pytest tests/companies/test_panel.py -q` — FAIL.
- [ ] **Step 3: Implement** `design.py`, `panel.py`, `build_panel.py` (zip → `facts.npz`) and `data_counts.py`. `data_counts.json` holds only what spec 7.1 allows: companies and rows per year, missingness per logical name and tag used, identity-failure counts by year and 2-digit SIC, exclusions by reason, fiscal-year collisions, continuing-fallback counts, the frozen cut points, and for each variable separately its quantiles and its within-company lag-1 autocorrelation. A test asserts no key of `data_counts.json` pairs P with a flow.
- [ ] **Step 4: Run** the tests — PASS; ruff; fast suite alone.
- [ ] **Step 5: Commit the code** — `companies: annual company panel with holdout lock, fit-only statistics and data-quality counts`.
- [ ] **Step 6: Real data (needs `SEC_USER_AGENT` from the owner).** `uv run python -m experiments.companies.download_sec`, then `build_panel`, then `data_counts` (allow_holdout stays False). Commit `results/companies/data_counts.json` with `git add -f` — `companies: data-quality counts of the fit sample (no relation between variables computed)`. If `SEC_USER_AGENT` is unset, stop and report NEEDS_CONTEXT.

---

### Task 4: Models, estimation and tests

**Files:**
- Create: `src/econostockes/companies/models.py`, `src/econostockes/companies/inference.py`, `tests/companies/test_models.py`, `tests/companies/test_inference.py`

**Interfaces:**
- Consumes: `CompanyPanel` (Task 3).
- Produces:
  - `MODELS: tuple[str, ...] = ("base", "darcy", "drag", "viscosity", "cf", "cf_plus_darcy")` with spec 5.3–5.4 meanings: base = a_t + ρ I_t−1 + γ S_t−1; darcy = base + c P_t−1; drag = base + g(c P_t−1) with x + β|x|x = y, β ≥ 0; viscosity = the last kept model with c replaced by c0·exp(−θ σ_t−1); cf = base + log K + leverage + cash + sales growth; cf_plus_darcy = cf + c P_t−1.
  - `forchheimer_inverse(y: np.ndarray, beta: float) -> np.ndarray` (closed form `sign(y)·(√(1+4β|y|) − 1)/(2β)`, `y` at β = 0).
  - `fit_model(name: str, panel, rows: np.ndarray, *, outcome: str = "I", base_terms=None) -> FittedModel` with `params: dict[str, float]`, `year_effects: dict[int, float]`, `predict(panel, rows) -> np.ndarray` (holdout years use the mean of fit-year effects; fit years use their own effect), `residuals`.
  - `twoway_clustered(X, e, firm, year) -> (cov, df)` — Cameron–Gelbach–Miller two-way covariance, `df = G − 1` with G the number of year clusters; `coef_test(fitted, "c", one_sided="greater")`.
  - `cv_keep(panel, rows, current: str, candidate: str, *, seed=19001, folds=10) -> dict` — paired fold differences of squared error, keep if mean gain > one SE; reuse the paired-SE idea of `econostockes.discovery.stage0_cv.one_se_choice` (do not import it if its table format does not fit; write the 5-line computation).
  - `block_permutation(panel, rows, *, draws=1000, seed=19002) -> dict` — reassign whole company histories of P across companies with equal year coverage, refit darcy, one-sided p of c.
  - `clustered_dm(loss_a, loss_b, firm) -> dict` — mean loss difference, company-clustered SE, one-sided p that model a has lower loss.

- [ ] **Step 1: Write the failing tests** (synthetic panels built in Python with numpy; Task 5's generator is not needed here)

```python
def test_forchheimer_inverse_limits():
    y = np.array([-1e6, -1.0, 0.0, 1e-9, 2.0, 1e6])
    assert np.allclose(forchheimer_inverse(y, 0.0), y)
    x = forchheimer_inverse(y, 0.5)
    assert np.all(np.isfinite(x)) and np.allclose(x + 0.5 * np.abs(x) * x, y)
def test_darcy_recovers_planted_c(): ...            # c = 0.05, n = 4000 rows -> estimate within 3 SE
def test_year_effects_absorb_pool_level(): ...      # adding a constant per year leaves c unchanged
def test_holdout_years_use_mean_year_effect(): ...
def test_twoway_df_is_years_minus_one(): ...
def test_cv_keep_rejects_noise_term(): ...          # a pure-noise regressor is not kept with seed 19001
def test_block_permutation_keeps_company_histories(): ...
def test_clustered_dm_sign(): ...                   # a strictly better model gets p < 0.05
def test_cf_plus_darcy_nests_cf(): ...
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement** (scipy.optimize.least_squares for drag and viscosity, started from the Darcy OLS fit; β bound ≥ 0). **Step 4: Run** — PASS; ruff; fast suite alone. Mark tests taking > 5 s `@pytest.mark.slow`.
- [ ] **Step 5: Commit** — `companies: model ladder, two-way clustered tests, CV keep rule, block permutation and clustered DM`.

---

### Task 5: Synthetic company panels in Rust

**Files:**
- Create: `rust/fluidnet/src/companies.rs`, `tests/companies/test_generator.py`
- Modify: `rust/fluidnet/src/lib.rs` (register the function)

**Interfaces:**
- Produces: `fluidnet.company_panel(mask: np.ndarray[bool] (n_companies, n_years), params: dict[str, float], seed: int) -> dict[str, np.ndarray]` returning `I`, `S`, `P` (n_companies, n_years, NaN where `mask` is False). `params` keys: `rho`, `gamma`, `c`, `beta` (drag, 0 = none), `c0`/`theta` (viscosity; θ = 0 = none), `p_ar` (P persistence), `s_ar`, `e_ar` (residual within-company autocorrelation), `t_df` (Student-t degrees of freedom of shocks; ≥ 3), `e_scale`, `p_scale`, `s_scale`, `year_sd`, `payout` (≥ 0: adds −payout·P to the outside part, the pecking-order world of spec 6.1). Sigma for viscosity computed inside from the simulated R = P + yearly level.

- [ ] **Step 1: Write the failing tests**

```python
def test_deterministic_by_seed(): ...
def test_mask_is_respected(): ...
def test_darcy_world_recovered_by_models_fit(): ...   # c planted 0.05 -> companies.models darcy estimate within 3 SE
def test_payout_world_gives_negative_c(): ...
def test_heavy_tails(): ...                           # t_df=3 -> sample kurtosis of shocks > 6 over 1e5 draws
def test_autocorrelations_match_params(): ...         # e_ar 0.4, p_ar 0.7 within 0.05 on a large panel
```

- [ ] **Step 2: Run** — FAIL. **Step 3: Implement** in Rust (reuse the crate's RNG in `rng.rs`); rebuild with `uv run maturin develop -m rust/fluidnet/pyproject.toml --release` (or the crate's documented command in its README). **Step 4: Run** — PASS; `cargo test` in `rust/fluidnet`; ruff; fast suite alone.
- [ ] **Step 5: Commit** — `fluidnet: synthetic company panels for the Stage 19 calibration`.

---

### Task 6: Calibration and the frozen rules

**Files:**
- Create: `src/econostockes/companies/calibrate.py`, `experiments/companies/calibrate.py`, `tests/companies/test_calibrate.py`
- Generated: `results/companies/frozen_rules.json` (committed with `-f`)

**Interfaces:**
- Consumes: `CompanyPanel`, `data_counts.json` (Task 3); models/inference (Task 4); `fluidnet.company_panel` (Task 5).
- Produces: `frozen_rules.json` with `design_version`, `git_sha`, `salt`, years, exclusions, cut points, yearly medians, `sd_P`, `c_min = 0.01 / sd_P`, seeds, folds, draws, generator settings matched to the fit sample (from 7.1-allowed statistics only: the common mask, P's and S's own autocorrelation and scale, base-model residual autocorrelation, kurtosis and scale), and the calibration results: power of test 1 at c_min (≥ 200 worlds), false-keep rate of drag and viscosity under the base world (≥ 200 worlds), recovery of planted drag and viscosity, and the sign of c in the payout world; `checksum` = sha256 of the canonical JSON without the checksum field. `load_frozen(path) -> dict` refuses a file whose checksum does not match.

- [ ] **Step 1: Write the failing tests** — `test_checksum_round_trip`, `test_load_frozen_refuses_tampered_file`, `test_c_min_definition`, `test_quick_calibration_writes_schema_valid_file` (with `--quick`: 5 worlds), `test_calibration_reads_no_relation_between_P_and_flows` (calibrate must not call `fit_model("darcy", ...)` on real rows — assert via a spy).
- [ ] **Step 2: Run** — FAIL. **Step 3: Implement**; the base model is fitted on real fit rows only to obtain residual autocorrelation/kurtosis/scale (spec 7.1). **Step 4: Run** — PASS; ruff; fast suite alone.
- [ ] **Step 5: Commit the code**, then run the full calibration in the background, alone, and commit `frozen_rules.json` — `companies: frozen Stage 19 rules and calibration (power at c_min, false keeps, recovery)`. Append any ruling made here to `docs/results/19-company-fluid-decisions.md` in the same commit. If power at c_min < 0.8, record it: the verdict will then be "not testable" by rule, and the run continues unchanged.

---

### Task 7: The fit (fit companies, 2012–2022; no holdout)

**Files:**
- Create: `src/econostockes/companies/run_fit.py`, `experiments/companies/run_fit.py`, `tests/companies/test_run_fit.py`
- Generated: `results/companies/fit.json` (committed with `-f`)

**Interfaces:**
- Consumes: `load_frozen` (Task 6); panel (Task 3); models/inference (Task 4).
- Produces: `fit.json`: `frozen_checksum`, `git_sha`, common-sample size and make-up; every model's parameters, year effects and fit-sample loss; verdict test 1 (estimate, two-way clustered SE, df, one-sided p, 95% interval) and test 2 (block permutation p); ladder keep decisions (drag, viscosity) with fold gains and SE; the spec 5.4 confound report (correlation of P with S and the variance-inflation factor of P in `cf_plus_darcy`); the same fits for the 7.4 sensitivity variants (R < 0 removed, industry-demeaned P, identity failures removed, outcome J, outcome ΔK/K, c by 2-digit SIC with ≥ 200 rows and by size quintile, the drain); `last_fy` = 2022; no holdout rows.

- [ ] **Step 1: Write the failing tests** — `test_refuses_changed_frozen_rules`, `test_quick_run_writes_schema_valid_fit` (synthetic panel), `test_no_row_after_2022_or_heldout_company`, `test_sensitivity_variants_listed`.
- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS; ruff; fast suite alone.
- [ ] **Step 5: Commit the code**, run the real fit alone, commit `fit.json` — `companies: Stage 19 fit on fit companies 2012-2022 (no holdout read)`.

---

### Task 8: The single-shot holdout and the write-up

**STOP before Step 5 and ask the owner, as in Stage 18. The holdout runs once.**

**Files:**
- Create: `src/econostockes/companies/holdout.py`, `experiments/companies/run_holdout.py`, `tests/companies/test_holdout.py`, `docs/results/19-company-fluid.md`
- Modify: `docs/results/19-company-fluid-decisions.md`, `docs/roadmap.md`
- Generated: `results/companies/holdout.json`, `results/companies/holdout_attempts.jsonl` (committed with `-f`)

**Interfaces:**
- Consumes: `fit.json`, `frozen_rules.json`, panel with `allow_holdout=True`.
- Produces: `holdout.json`: per holdout set A, B (verdict) and C (reported): squared error and MAE of every model; test 3 (darcy vs base) and test 4 (cf_plus_darcy vs cf, with c > 0 there) by `clustered_dm`; the verdict word by spec 7.3 (present / reversed / absent / fails test N / not testable); best overall model per set; the 7.4 variants scored on A and B; pins verified before and after (frozen rules checksum, fit.json sha256, facts.npz sha256, clean tree); zero refit.

- [ ] **Step 1: Write the failing tests** — `test_refuses_without_confirm_flag`, `test_refuses_on_changed_pin_or_dirty_tree`, `test_refuses_if_output_exists`, `test_verdict_words` (one synthetic case per word, including "absent" needing power ≥ 0.8 and the interval below c_min, and "not testable" when power < 0.8), `test_zero_refit` (parameters identical before and after scoring), `test_attempts_log_written_before_load`.
- [ ] **Step 2: Run** — FAIL. **Step 3: Implement.** **Step 4: Run** — PASS; ruff; fast suite alone; commit the code — `companies: single-shot holdout scoring and verdicts (synthetic tests only)`.
- [ ] **Step 5: Ask the owner. On their word:** `uv run python -m experiments.companies.run_holdout --confirm-frozen`, once, alone. If it raises before any score is written or printed, fix, record, rerun; otherwise no second run. Commit the outputs — `companies: Stage 19 single-shot holdout`.
- [ ] **Step 6: Write `docs/results/19-company-fluid.md`** following `docs/results/17-founders.md` and `18-fluid-role-discovery.md` conventions (every number from the JSON with its command and commit; tested / consistent with / mechanical labels; *Interpretation* marked; "In short"); state the sign convention (high pull = depression, the reverse of Stage 18) and every limit (book returns, current SIC, as-first-reported, persistence not claimed as inertia, the new keep rule). Finish the decisions file; add the roadmap row in the file's existing style. Sweep every number against the JSON (0 mismatches). Commit — `docs: Stage 19 company-level fluid test results`.
