"""Read Ken French's 49 industries and the US market into one small file.

Source (downloaded 2026-12-25 with the owner's permission, made from the 202610 CRSP database):
https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html

Usage: uv run python -I experiments/fluid/french_data.py data/raw/french_library data/interim/french/industries.npz
"""
import pathlib
import sys
import zipfile

import numpy as np


def text(folder, name):
    with zipfile.ZipFile(folder / f"{name}_CSV.zip") as z:
        return z.read(f"{name}.csv").decode("latin-1").splitlines()


def table(lines, title):
    """The monthly rows under a title (or under the first header line): (months, values), missing as nan."""
    start = next(i for i, x in enumerate(lines) if x.strip().startswith(title))
    rows = []
    for x in lines[start + 1:]:
        cells = x.split(",")
        if len(cells[0].strip()) == 6 and cells[0].strip().isdigit():
            rows.append([float(c) for c in cells])
        elif rows:
            break
    a = np.array(rows)
    v = a[:, 1:]
    return a[:, 0].astype(int), np.where((v == -99.99) | (v == -999), np.nan, v)


if __name__ == "__main__":
    folder, out = map(pathlib.Path, sys.argv[1:3])
    ind = text(folder, "49_Industry_Portfolios")
    months, returns = table(ind, "Average Value Weighted Returns -- Monthly")
    same, firms = table(ind, "Number of Firms in Portfolios")
    also, factors = table(text(folder, "F-F_Research_Data_Factors"), ",Mkt-RF")
    assert (months == same).all() and (months == also).all() and returns.shape[1] == 49
    market = factors[:, 0] + factors[:, 3]
    np.savez(out, months=months, returns=returns.T / 100, firms=firms.T, market=market / 100)
    print(months[0], months[-1], returns.shape, "market a month: mean %.2f%% sd %.2f%%" % (market.mean(), market.std()))
