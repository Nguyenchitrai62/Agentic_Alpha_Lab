"""PLAN.md, descriptive part: does a stronger signal earn more per unit of position? Selection years only, clock 0."""
import importlib.util, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; RD = ROOT / "research/parallel/rounds/parallel-20260906-r2"
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
v = load("v221d", RD / "v221/v221_grid_hysteresis.py"); fw = load("fwd", ROOT / "scripts/forward_v205.py"); books, opens = v.eu.er.v154_books(); B = fw.research_books_d2(v.eu).reindex(books.index).fillna(0.0)[list(books.columns)]
O = opens[B.columns].reindex(B.index); A = [pd.Timestamp(f"{y}-09-24", tz="UTC") for y in range(2021, 2026)]
# as the engine: the row labelled t decides at the close of bar t, holds from open(t+1)
for h, nm in ((1, "next 4 h"), (6, "next 24 h")):
    R = O.shift(-1 - h) / O.shift(-1) - 1; print(nm, "- bps per unit of position, by fifth of |w| (weak .. strong), edges from the 365 days before each year")
    for y in range(4):
        m = (B.index >= A[y]) & (B.index < A[y + 1] - pd.Timedelta(days=2)); w, r = B[m].to_numpy().ravel(), R[m].to_numpy().ravel(); ok = np.isfinite(r) & (np.abs(w) >= .004); w, r = w[ok], r[ok]
        p = B[(B.index >= A[y] - pd.Timedelta(days=365)) & (B.index < A[y])].abs().to_numpy().ravel(); p = p[p >= .004]; e = np.quantile(p, [.2, .4, .6, .8]) if len(p) > 500 else np.quantile(np.abs(w), [.2, .4, .6, .8])
        q = np.searchsorted(e, np.abs(w)); print("  ", A[y].year, [round(1e4 * float(np.mean((np.sign(w) * r)[q == k])), 1) for k in range(5)], "n", [int((q == k).sum()) for k in range(5)], "" if len(p) > 500 else "(edges from the year itself)")
