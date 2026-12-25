"""PLAN.md: every ladder fill of the majors on both venues, same rules (2 bps beyond the limit on entry and take-profit) -> fills.parquet and the comparison, selection years only."""
import gc
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[2]; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); K = (2.5, 3., 3.5, 4., 5.); U = lambda x: pd.Timestamp(x, tz="UTC"); G = pd.date_range(U("2021-06-01"), U("2025-09-24"), freq="1min", inclusive="left"); b0 = int(G[0].timestamp()) // 60
def binance(s):
    d = R / ("data/raw/btc_intraday_20260924" if s == "BTCUSDT" else "data/raw/majors_intraday_20260924"); f = [x for x in sorted(d.glob("klines_1m_20*.parquet" if s == "BTCUSDT" else f"{s}_1m_20*.parquet")) if 2021 <= int(x.stem[-4:]) <= 2025]; m = pd.concat([pd.read_parquet(x, columns=["open_time", "open", "high", "low", "close"]) for x in f]); m["open_time"] = pd.to_datetime(m["open_time"], utc=True); return m.drop_duplicates("open_time").set_index("open_time").reindex(G)
def bybit(s): m = pd.read_parquet(R / f"data/raw/bybit_linear_1m_20261004/{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); m["open_time"] = pd.to_datetime(m["open_time"], unit="ms", utc=True); return m.set_index("open_time").reindex(G)
def ladder(m, c, si):
    o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); a = np.arange(c * 60, len(o) - 240, 240); op = o[a]; sg = pd.Series(op).pct_change().rolling(360, min_periods=360).std().to_numpy(); out = []
    for i, o0, g in zip(a, op, sg):
        if not np.isfinite(g) or not np.isfinite(o[i + 240]): continue
        L, X, C5 = l[i:i + 240], h[i:i + 240], cl[i:i + 240]
        for r, k in enumerate(K):
            e = o0 * (1 - k * g); w = np.flatnonzero(L[16:239] < e * (1 - 2e-4))
            if not len(w): break
            f = 16 + int(w[0]); t = np.flatnonzero(X[f + 1:] > e * (1 + g) * (1 + 2e-4)); t = f + 1 + t[0] if len(t) else 999; mk = np.arange(240); st = np.flatnonzero((mk > f) & (mk % 5 == 4) & (C5 < e * (1 - 4 * g))); st = st[0] if len(st) else 999; bk = np.flatnonzero(L[f:] < e * (1 - 8 * g)); bk = f + bk[0] if len(bk) else 999; x = min(t, st, bk)
            if x == 999: y, kind = o[i + 240] / e - 1 - .00095, "time"
            elif bk <= min(t, st): y, kind = (e * (1 - 8 * g) + L[bk]) / 2 / e - 1 - .00075, "stop"
            elif st < t: y, kind = o[i + st + 1] / e - 1 - .00095, "stop"
            else: y, kind = g - .0004, "tp"
            if np.isfinite(y): out.append((si, c, i + b0, r, f, e, g, y / g, kind))
    return out
V = {}
for n, get in (("binance", binance), ("bybit", bybit)):
    q = []
    for si, s in enumerate(S): m = get(s); q += [x for c in range(4) for x in ladder(m, c, si)]; del m; gc.collect()
    V[n] = pd.DataFrame(q, columns=["coin", "clock", "T", "rung", "f", "e", "g", "y", "kind"]); V[n]["y"] = V[n].y.clip(-6, 6)
J = V["binance"].merge(V["bybit"], on=["coin", "clock", "T", "rung"], how="outer", suffixes=("_bn", "_by"), indicator=True); J["day"] = J["T"] // 1440; J["yr"] = np.searchsorted([int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)], J["T"], side="right") + 2020; J = J[J.yr >= 2021]; J.to_parquet(H / "fills.parquet")
for nm, g in (("fills on both", J[J._merge == "both"]), ("Binance only", J[J._merge == "left_only"]), ("Bybit only", J[J._merge == "right_only"])): print(f"{nm:14s} {len(g):6d} | mean result, sigma: Binance {g.y_bn.mean():+.3f} Bybit {g.y_by.mean():+.3f} | by year", [(int(y), len(q), round(float(q.y_bn.mean()), 3), round(float(q.y_by.mean()), 3)) for y, q in g.groupby("yr")])
B = J[J._merge == "both"]; print("exits of the shared fills, Binance -> Bybit"); print(pd.crosstab(B.kind_bn, B.kind_by).to_string()); d = B.y_by - B.y_bn; print("shared fills with a different exit", f"{(B.kind_bn != B.kind_by).mean():.1%}", "carry", f"{d[B.kind_bn != B.kind_by].sum() / d.sum():.0%}", "of the shared difference", round(float(d.sum()), 1), "sigma; Bybit bid against Binance bid, bps: median", round(float(((B.e_by / B.e_bn - 1) * 1e4).median()), 2)); print("by coin, Bybit minus Binance, total sigma", {S[c][:-4]: round(float(q.y_by.sum() - q.y_bn.sum()), 1) for c, q in J.groupby("coin")})
