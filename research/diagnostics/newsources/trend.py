"""M1 of PLAN.md. trend.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; U = "SPY QQQ IWM SMH EWY EWJ FXI GLD SLV USO UNG XLE".split(); d = pd.read_parquet(R / "data/raw/newsources_20261224/yahoo.parquet"); d = d[d.s.isin(U)]; d["day"] = d.date.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
P = d.drop_duplicates(["s", "day"]).pivot(index="day", columns="s", values="adj").ffill(); r = P.pct_change(); lo, hi = ("2014-01-01", "2023-12-31") if sys.argv[1] == "sel" else ("2024-01-01", "2025-12-31")
sc = (.10 / (r.rolling(60).std() * 252 ** .5)).clip(upper=2); sig = sum(np.sign(P / P.shift(k) - 1) for k in (21, 63, 252)) / 3; wk = pd.Series(P.index, P.index).dt.isocalendar().week; last = wk != wk.shift(-1)
def pnl(s):
    W = (s * sc / 12).where(last, np.nan).ffill().shift(1).fillna(0); g = (W * r.fillna(0)).sum(axis=1); c = W.diff().abs().sum(axis=1) * 5.5e-4 + W.clip(lower=0).sum(axis=1) * .05 / 252; k = .15 / float((g.loc["2010":"2013"]).std() * 252 ** .5); return k * (g - c), k
def st(x): x = x.loc[lo:hi]; e = (1 + x).cumprod(); y = x.groupby(x.index.year).sum() * 100; return dict(mo=round(100 * (e.iloc[-1] ** (21 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 252 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1), pos=round(float((y > 0).mean()), 2), years={int(a): round(b, 1) for a, b in y.items()})
for n, s in (("M1 trend", sig), ("buy and hold", sig * 0 + 1)): x, k = pnl(s); print(n, "scale", round(k, 2), json.dumps(st(x)))
