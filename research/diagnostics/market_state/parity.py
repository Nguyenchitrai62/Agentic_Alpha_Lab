"""PLAN.md, new data: live sources against the research stores where they overlap, and live shares against research shares 2026-08-20 .. 09-20."""
import sys
from pathlib import Path
import joblib, numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(R / "scripts")); import state_shadow as sh
u = sh.utc; L = sh.LIVE
def cmp(n, a, b, tol):
    j = pd.concat([a[~a.index.duplicated()], b[~b.index.duplicated()]], axis=1, keys=["a", "b"]).dropna(); print(f"{n:28s} common {len(j):6d} equal within {tol}: {float(np.isclose(j.a, j.b, rtol=tol, atol=1e-9).mean()):.4f} largest relative gap {float(((j.a - j.b).abs() / j.a.abs().clip(lower=1e-9)).max()) if len(j) else np.nan:.4g}")
g = lambda p, k, v: (lambda d: pd.Series(d[v].to_numpy(float), u(d[k]).dt.floor("min")))(pd.read_parquet(p, columns=[k, v]))
for s in ("BTCUSDT", "XRPUSDT"):
    cmp(f"premium {s}", g(R / f"data/raw/binance_premium_20260928/{s}_premium_1m.parquet", "open_time", "close"), g(L / f"prem_{s}.parquet", "open_time", "close"), 1e-6); cmp(f"funding {s}", g(R / f"data/raw/binance_premium_20260928/{s}_funding.parquet", "calc_time", "last_funding_rate"), g(L / f"fund_{s}.parquet", "t", "rate"), 1e-6)
    for c in ("sum_open_interest", "sum_toptrader_long_short_ratio", "count_long_short_ratio", "sum_taker_long_short_vol_ratio"): cmp(f"{c[:20]} {s[:3]}", g(R / f"data/raw/um_metrics_20260926/{s}_metrics.parquet", "create_time", c), g(L / f"metrics_{s}.parquet", "create_time", c), 1e-4)
cmp("funding DOGE", g(R / "data/raw/xs_universe_20260924/DOGEUSDT_funding.parquet", "fundingTime", "fundingRate"), g(L / "fund_DOGEUSDT.parquet", "t", "rate"), 1e-6); cmp("DVOL", g(R / "data/raw/dvol_20260924/dvol_hourly.parquet", "avail_utc", "dvol_close"), g(L / "dvol.parquet", "avail_utc", "dvol_close"), 1e-4)
b = pd.read_parquet(R / "data/raw/bitfinex_20261004/bitfinex_margin_1h.parquet").BTC_long; b.index = u(b.index); cmp("Bitfinex longs", b, g(L / "bitfinex.parquet", "t", "BTC_long"), 1e-4); cmp("BTC 1 h close", g(R / "data/raw/ma_ribbon_20260924/klines_1h.parquet", "open_time", "close"), g(L / "k1h_BTCUSDT.parquet", "open_time", "close"), 1e-6)
# the API part of the metrics against the archive part, by the level around the seam
d = pd.read_parquet(L / "metrics_BTCUSDT.parquet").set_index("create_time"); print("metrics rows, archive then API, last rows\n", d.iloc[[-900, -880, -3, -2, -1]][["sum_open_interest", "sum_toptrader_long_short_ratio", "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]].round(4).to_string()); st = d.index.to_series().diff().value_counts().head(3).to_dict(); print("steps", st)
a, e = pd.Timestamp("2026-08-20", tz="UTC"), pd.Timestamp("2026-09-20", tz="UTC"); x = sh.shares(a, e)
Z = np.load(sh.BARS); ns, _, _ = sh.tables(e); k = (Z["coin"] < 5) & (Z["T"] >= sh.ms(a) // 60000) & (Z["T"] <= sh.ms(e) // 60000); T, c, cl = Z["T"][k], Z["coin"][k], Z["clock"][k]; own = np.c_[Z["dir"][k][:, 16:22], Z["neu"][k][:, 16:17]].astype("float32"); m = joblib.load(sh.MODEL); q = pd.DataFrame({"T": T, "coin": c, "clock": cl})
for side, n in ((1., "long"), (-1., "short")): X = ns["state"](T, c, own, np.full(len(T), side)); q["r_" + n] = np.mean([np.clip(1 + .5 * (f.predict(X) - mu) / sd, 0, 1.5) for f, mu, sd in m], 0)
j = q.merge(x, on=["T", "coin", "clock"]); print("shares compared", len(j), "of", len(q))
for n in ("long", "short"): g_ = (j["r_" + n] - j[n]).abs(); print(n, "median gap", round(float(g_.median()), 4), "95 %", round(float(g_.quantile(.95)), 4), "max", round(float(g_.max()), 3), "mean share", round(float(j[n].mean()), 3))
