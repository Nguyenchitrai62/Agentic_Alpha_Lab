"""F1 of PLAN.md: weekly long spot / short perp on the 10 perps with the highest trailing 7-day funding among the 60 most traded. Actual funding (labelled). funding.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend")); import model as m
F = m.frames(); P, QV, FH = F["p"], F["qv"], F["f_hold"]; T = lambda s: pd.Timestamp(s, tz="UTC"); lo, hi = (T("2021-09-24"), T("2025-09-24")) if sys.argv[1] == "sel" else (T("2025-09-24"), T("2026-12-20"))
med = QV.rolling(30, min_periods=20).median().shift(1); tr = FH.rolling(7, min_periods=7).sum().shift(1); W = pd.DataFrame(0., P.index, P.columns); cur = None
for i, d in enumerate(P.index):
    if d.dayofweek == 0 or cur is None:
        u = med.loc[d].where(P.loc[d].notna()).nlargest(60).index; z = tr.loc[d, u].dropna(); z = z[z > 0].nlargest(10).index; cur = z
    W.loc[d, cur] = .1
g = (W * FH.fillna(0)).sum(axis=1); c = (W - W.shift(1).fillna(0)).abs().sum(axis=1) * .00155; x = (g - c); x = x[(x.index >= lo) & (x.index < hi)]; gg = g[(g.index >= lo) & (g.index < hi)]
def st(x): e = (1 + x).cumprod(); return dict(mo=round(100 * (e.iloc[-1] ** (30.4 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 365 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 2))
yr = (x.index - pd.DateOffset(months=8, days=23)).year; r = dict(net=st(x), gross=st(gg), years={int(k): round(100 * float(v), 1) for k, v in x.groupby(yr).sum().items()}, turnover_week=round(float((W - W.shift(1).fillna(0)).abs().sum(axis=1).loc[lo:hi].mean() * 7), 2), neg_funding_days=round(float((gg < 0).mean()), 2)); print(json.dumps(r)); print("sign check: mean funding of BTC per day, %", round(100 * float(FH["BTCUSDT"].loc[lo:hi].mean()), 4))
(H / f"funding_{sys.argv[1]}.json").write_text(json.dumps(r))
