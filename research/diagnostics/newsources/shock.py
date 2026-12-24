"""Descriptive: headlines per hour around the largest hourly BTC moves, and what the price does afterwards, with and without heavy news. 2021-09-24 .. 2025-09-23."""
import importlib.util, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; s = importlib.util.spec_from_file_location("o", R / "research/diagnostics/ordstyle/ordstyle.py"); o = importlib.util.module_from_spec(s); s.loader.exec_module(o)
op, h, l, c = o.minutes("BTCUSDT"); ix = pd.date_range(o.T0, periods=len(c), freq="min"); H = pd.Series(c, ix).resample("h").last(); H = H[(H.index >= o.Y[0]) & (H.index < o.Y[4])]; r = np.log(H).diff(); z = r / r.rolling(720).std().shift(1)
n = pd.read_parquet(R / "data/raw/news_20261224/tb.parquet"); n["t"] = pd.to_datetime(n.lastmod, utc=True, format="ISO8601"); u = pd.to_datetime(n.url.str.extract(r"/(20\d\d-\d\d-\d\d)-")[0], utc=True); n = n[(n.t - u) < pd.Timedelta(days=2)]
N = n.set_index("t").url.resample("h").size().reindex(H.index, fill_value=0); base = N.groupby([N.index.dayofweek, N.index.hour]).transform("mean"); X = N / base.clip(lower=.05); X = X.clip(upper=20)
e = z[z.abs() > 5].index; k = [e[0]]
for t in e[1:]:
    if t - k[-1] > pd.Timedelta(hours=24): k.append(t)
print("shocks (> 5 sigma in one hour, one per 24 h):", len(k)); print("news / normal by hour from the shock hour:", {d: round(float(np.mean([X.get(t + pd.Timedelta(hours=d), np.nan) for t in k])), 2) for d in range(-6, 9)})
q = pd.DataFrame([(t, r[t], sum(N.get(t + pd.Timedelta(hours=d), 0) for d in (0, 1)) / max(.1, sum(base.get(t + pd.Timedelta(hours=d), 0) for d in (0, 1))), *[np.sign(r[t]) * (np.log(H.asof(t + pd.Timedelta(hours=1 + j)) / H[t + pd.Timedelta(hours=1)]) if t + pd.Timedelta(hours=1) in H.index else np.nan) * 1e4 for j in (4, 24, 72)]) for t in k], columns=["t", "r", "news", "c4", "c24", "c72"])
q["heavy"] = q.news > q.news.median(); print("continuation (+) or reversal (-) in bps after the hour following the shock:"); print(q.groupby("heavy")[["c4", "c24", "c72"]].agg(["mean", "sem", "size"]).round(0).to_string()); print(q.assign(y=q.t.dt.year).groupby(["y", "heavy"]).c24.mean().unstack().round(0).to_string())
