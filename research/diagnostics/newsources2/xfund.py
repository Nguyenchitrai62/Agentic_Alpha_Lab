"""X1 of PLAN.md. xfund.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend")); import model as m
F = m.frames(); QV = F["qv"]; R = H.parents[2]; T = lambda s: pd.Timestamp(s, tz="UTC"); lo, hi = (T("2021-09-24"), T("2025-09-24")) if sys.argv[1] == "sel" else (T("2025-09-24"), T("2026-12-20"))
b = pd.read_parquet(R / "data/raw/newsources2_20261224/bybit_funding.parquet"); day = lambda t: (t - pd.Timedelta(minutes=1)).dt.floor("D"); B = b.groupby([day(b.t), "s"]).rate.sum().unstack(); N = {}
for s in B.columns:
    p = R / f"data/raw/um_all_20261224/{s}_funding.parquet"
    if p.exists(): f = pd.read_parquet(p); r = [c for c in f.columns if "rate" in c.lower()][0]; t = [c for c in f.columns if "time" in c.lower()][0]; q = pd.to_datetime(f[t], utc=True); N[s] = f[r].astype(float).groupby(day(q)).sum()
N = pd.DataFrame(N); ix = N.index.intersection(B.index); c = N.columns.intersection(B.columns); G = (N.loc[ix, c] - B.loc[ix, c]); med = QV.rolling(30, min_periods=20).median().shift(1).reindex(ix); tr = G.rolling(7, min_periods=7).sum().shift(1); W = pd.DataFrame(0., ix, c); cur = {}
for d in ix:
    if d.dayofweek == 0 or not cur:
        u = [s for s in med.loc[d].dropna().nlargest(40).index if s in c]; z = tr.loc[d, u].dropna(); k = z.abs().nlargest(10).index; cur = {s: np.sign(z[s]) * .1 for s in k}
    for s, v in cur.items(): W.at[d, s] = v
g = (W * G.fillna(0)).sum(axis=1); x = g - W.diff().abs().sum(axis=1).fillna(0) * 2 * .00075; x, g = x[(x.index >= lo) & (x.index < hi)], g[(g.index >= lo) & (g.index < hi)]
def st(x): e = (1 + x).cumprod(); return dict(mo=round(100 * (e.iloc[-1] ** (30.4 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 365 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 2))
print("X1 net", json.dumps(st(x)), "gross", json.dumps(st(g)), "years", {int(k): round(100 * float(v), 1) for k, v in x.groupby((x.index - pd.DateOffset(months=8, days=23)).year).sum().items()}, "coins", len(c), "| price gap between the exchanges NOT modelled")
