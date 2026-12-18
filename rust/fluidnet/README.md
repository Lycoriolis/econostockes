# fluidnet

Batched network fluid simulator for the fluid role discovery
(design: `docs/superpowers/specs/2026-12-13-fluid-role-discovery-design.md`, sections 5 and 8).
Rust with a PyO3 binding; Python calls `fluidnet.simulate_batch`.

## Build

The crate is a uv workspace member with maturin as its build backend, and a dependency of
`econostockes`. From the repository root:

```bash
uv sync                                   # builds (release) and installs fluidnet into .venv
uv run python -c "import fluidnet"        # uv run rebuilds it first when rust/fluidnet changed
uv sync --reinstall-package fluidnet      # force a rebuild
```

uv decides on a rebuild from `tool.uv.cache-keys` in `pyproject.toml` (the Rust sources,
`Cargo.toml`, `Cargo.lock`). A build takes about 20 s.

## Test

```bash
cargo test --manifest-path rust/fluidnet/Cargo.toml       # integrator invariants, no Python
uv run pytest tests/discovery/test_rust_simulator.py -v   # parity with the NumPy reference, speed
```

`cargo test` builds without the `python` feature, so it needs no interpreter.

## Layout

- `src/sim.rs`: the integrator; its module comment states the law sub-step by sub-step.
- `src/rng.rs`: Xoshiro256++ streams, one per `(seed, batch member)`.
- `src/companies.rs`: Stage 19 synthetic company panels (`fluidnet.company_panel`, company spec
  `docs/superpowers/specs/2026-12-18-company-fluid-test-design.md` 6.1); its module comment
  states the law. Tested from Python in `tests/companies/test_generator.py`.
- `src/lib.rs`: the Python binding; the docstring of `simulate_batch` gives every argument's
  shape and units (`help(fluidnet.simulate_batch)`).
- `tests/simulator.rs`: conservation, exact continuity, `tau -> 0` gives Darcy, steady state,
  seeds, drag laws, input checks.
- The NumPy reference used for parity is `src/econostockes/discovery/reference_sim.py`.
