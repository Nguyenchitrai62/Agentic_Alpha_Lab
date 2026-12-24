"""N1 of PLAN.md: G2 dip fills and the number of The Block headlines in the two hours before the fill. Only headlines whose time stamp is on the date in the address or the next day (later edits removed). news.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; T = lambda s: pd.Timestamp(s, tz="UTC"); lo, hi = (T("2021-09-24"), T("2025-09-24")) if sys.argv[1] == "sel" else (T("2025-09-24"), T("2026-09-24"))
n = pd.read_parquet(R / "data/raw/news_20261224/tb.parquet"); n["t"] = pd.to_datetime(n.lastmod, utc=True, format="ISO8601"); u = pd.to_datetime(n.url.str.extract(r"/(20\d\d-\d\d-\d\d)-")[0], utc=True); n = n[(n.t - u) < pd.Timedelta(days=2)]; nt = np.sort(n.t.to_numpy().astype("datetime64[ns]").astype("int64"))
r = pd.read_parquet(R / "research/diagnostics/align4p/rungs_g2.parquet"); r = r[(r.t >= lo) & (r.t < hi)].copy()
ft = pd.read_parquet(R / "research/diagnostics/align4p/rungs_g2.parquet", columns=["t", "kind"]); print(r.kind.value_counts().to_dict(), "| t is the EXIT time of a rung; its 4h window start is used as the decision time")
# rung rows carry exit times only: decide at the start of the 4h window of the clock (s), which is before every fill
w0 = (r.t - pd.to_timedelta(r.s, unit="h") - pd.Timedelta(seconds=1)).dt.floor("4h") + pd.to_timedelta(r.s, unit="h"); r["w"] = w0
def cnt(t): a = t.to_numpy().astype("datetime64[ns]").astype("int64"); return np.searchsorted(nt, a) - np.searchsorted(nt, a - int(2 * 3600e9))
g = pd.DataFrame({"t": pd.date_range(lo - pd.Timedelta(days=120), hi, freq="h")}); g["c"] = cnt(g.t); g["h"] = g.t.dt.dayofweek * 24 + g.t.dt.hour; g["q"] = g.groupby("h").c.transform(lambda x: x.shift(1).rolling(13, min_periods=10).quantile(.8)); g["hot"] = (g.c > g.q) & g.q.notna()
r = r.merge(g[["t", "c", "hot"]].rename(columns={"t": "w"}), on="w", how="left"); r["y"] = (r.t - pd.DateOffset(months=8, days=23)).dt.year; r["bp"] = 1e4 * r.ret; r["day"] = r.t.dt.floor("D")
print("share hot", round(float(r.hot.mean()), 3), "hours hot", round(float(g.hot.mean()), 3)); m = r.groupby("hot").bp.agg(["size", "mean", "median"]); print(m.round(1)); d = r.pivot_table(index="y", columns="hot", values="bp", aggfunc="mean"); d["diff"] = d[True] - d[False]; print(d.round(1))
obs = m.loc[True, "mean"] - m.loc[False, "mean"]; rng = np.random.default_rng(0); W = r.groupby("w").agg(b=("bp", "sum"), k=("bp", "size"), hot=("hot", "first")); W["mth"] = W.index.strftime("%Y%m"); c = []
for _ in range(1000): h = W.groupby("mth").hot.transform(lambda x: rng.permutation(x.to_numpy())).astype(bool); c.append(W.b[h].sum() / W.k[h].sum() - W.b[~h].sum() / W.k[~h].sum())
print("hot minus calm, bps", round(obs, 1), "| share of shuffles that are lower", round(float(np.mean(np.array(c) < obs)), 3), "| shuffle 5/95", np.round(np.percentile(c, [5, 95]), 1))
