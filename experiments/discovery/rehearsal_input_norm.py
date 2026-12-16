"""Task 10 rehearsal check: the size of the DMDc input operator at 47 and at 246 quarters.

    uv run python -m experiments.discovery.rehearsal_input_norm

Reproduces the norms in holdout_design.INPUT_DSA["rehearsal_finding"] (88.8 at 47 quarters,
0.93 at 246). It fits spectral.fit_dmdc with the frozen settings (5 delays, rank 10, inputs
S_t and 1 / spread_t, as holdout.input_dsa does) to observed J on the rehearsal window
2003Q2-2014Q4 and on the whole fit window 1953Q3-2014Q4, and prints the Frobenius norms of A
and B. It reads the fit window only (allow_holdout=False), never a 2015+ quarter, and writes
nothing.
"""

import sys

import numpy as np


def main(argv=None) -> int:
    from econostockes.discovery import holdout_design as hd
    from econostockes.discovery.panel import load_discovery_panel
    from econostockes.discovery.spectral import fit_dmdc

    from experiments.common import log

    p = load_discovery_panel("2014Q4", allow_holdout=False)
    n = 8  # the eight sectors; the slack is excluded, as in holdout.score
    windows = {"rehearsal 2003Q2-2014Q4 (47 quarters)": (hd.REHEARSAL["first"], hd.REHEARSAL["last"]),
               "fit window 1953Q3-2014Q4 (246 quarters)": (p.quarters[0], p.quarters[-1])}
    for label, (first, last) in windows.items():
        a, b = p.quarters.index(first), p.quarters.index(last)
        J = np.asarray(p.J[a:b + 1, :n], dtype=float)
        u = np.column_stack([p.S[a:b + 1], 1.0 / p.spread[a:b + 1]])
        fit = fit_dmdc(J, u, delays=5, rank=10)
        log(f"{label}: |A|_F {np.linalg.norm(fit.A):.4f}, |B|_F {np.linalg.norm(fit.B):.4f}, "
            f"B shape {fit.B.shape}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
