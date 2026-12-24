"""Rank correlation of each book / forecast with the risk-scaled 7-day move, selection years only."""
import importlib.util, sys
from pathlib import Path
import pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; load = lambda n, p: (lambda s: (lambda m: (s.loader.exec_module(m), m)[1])(importlib.util.module_from_spec(s)))(importlib.util.spec_from_file_location(n, ROOT / p))
v = load("v221i", "research/parallel/rounds/parallel-20260906-r2/v221/v221_grid_hysteresis.py"); fw = load("fwi", "scripts/forward_v205.py"); P = pd.read_parquet(H / "panel.parquet", columns=["t", "sym", "y42"]).dropna(); Y = P.pivot(index="t", columns="sym", values="y42"); B = {"six members": fw.research_books_d2(v.eu)} | {p.stem: pd.read_parquet(p) for p in (H / "U.parquet", H / "U1.parquet", H / "BIG.parquet") if p.exists()}
for n, w in B.items():
    r = []
    for y in range(2021, 2025): a, b = (pd.Timestamp(f"{q}-09-24", tz="UTC") for q in (y, y + 1)); x = w[(w.index >= a) & (w.index < b)]; z = Y.reindex(x.index)[list(x.columns)]; r.append(round(float(pd.Series(x.to_numpy().ravel()).corr(pd.Series(z.to_numpy().ravel()), method="spearman")), 3))
    print(f"{n:12s} IC by year {r} mean {sum(r) / 4:.3f} | mean gross {w[(w.index >= '2021-09-24') & (w.index < '2025-09-24')].abs().sum(axis=1).mean():.2f} | corr with the six {w.stack().corr(B['six members'].stack()):.2f}")
