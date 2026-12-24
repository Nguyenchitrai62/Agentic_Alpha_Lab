"""PLAN.md: event study of the following bid. study.py  (selection years, second venue, 2020-21; prints nothing after 2025-09-23)"""
import gc, json, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; S = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"); U = lambda x: pd.Timestamp(x, tz="UTC"); H = Path(__file__).resolve().parent; END = U("2025-09-24")
def binance(s, a, b):
    d = R / ("data/raw/btc_intraday_20260924" if s == "BTCUSDT" else "data/raw/majors_intraday_20260924"); f = sorted(d.glob("klines_1m_20*.parquet" if s == "BTCUSDT" else f"{s}_1m_20*.parquet")); f = [x for x in f if a.year <= int(x.stem[-4:]) <= b.year]
    m = pd.concat([pd.read_parquet(x, columns=["open_time", "open", "high", "low", "close"]) for x in f]); m["open_time"] = pd.to_datetime(m["open_time"], utc=True); m = m.drop_duplicates("open_time").set_index("open_time").sort_index().astype(float); return m[(m.index >= a) & (m.index < b)]
def bybit(s, a, b):
    x = pd.read_parquet(R / f"data/raw/bybit_linear_1m_20261004/{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); x["open_time"] = pd.to_datetime(x["open_time"], unit="ms", utc=True); x = x.set_index("open_time").astype(float); x = x[(x.index >= a) & (x.index < b)]
    return pd.concat([binance(s, a, x.index[0]), x]) if x.index[0] > a else x
def trades(m, c, lag=0, hold=60, tp=.5, sl=2.):
    m = m.reindex(pd.date_range(m.index[0], m.index[-1], freq="1min")); op, hi, lo, cl = (m[k].to_numpy() for k in ("open", "high", "low", "close")); bar = m.index.floor("4h"); o4 = m["open"].groupby(bar).first(); sg = o4.pct_change().rolling(360, min_periods=360).std().reindex(bar).to_numpy()  # last return ends at this bar's open
    d = c * sg; ref = np.roll(cl, 1 + lag); ref[:1 + lag] = np.nan; bid = ref * (1 - d); hit = np.flatnonzero(lo < bid * (1 - 2e-4)); out = []; free = 0; n = len(cl); idx = m.index
    for i in hit:
        if i < free or i + hold + 1 >= n: continue
        e, k = bid[i], d[i]; t, s = e * (1 + tp * k), e * (1 - sl * k); r = None; j = i
        if op[i] < e: e_ = e  # a gap below the bid still fills at the limit
        if lo[i] <= s: r, kind = (s + lo[i]) / 2 / e - 1 - .00075, "sl"
        else:
            L, X = lo[i + 1:i + 1 + hold], hi[i + 1:i + 1 + hold]; a = np.flatnonzero(L <= s); b = np.flatnonzero(X > t * (1 + 2e-4)); a = a[0] if len(a) else 10 ** 9; b = b[0] if len(b) else 10 ** 9
            if a <= b and a < 10 ** 9: j = i + 1 + a; r, kind = (s + lo[j]) / 2 / e - 1 - .00075, "sl"
            elif b < 10 ** 9: j = i + 1 + b; r, kind = t / e - 1 - .0004, "tp"
            else: j = i + hold; r, kind = op[j + 1] / e - 1 - .00095, "time"
        if not np.isfinite(r): continue
        if idx[i].floor("8h") != idx[j].floor("8h"): r -= 1e-4
        out.append((idx[i], r, kind, k)); free = j + 1
    return out
def table(T, a, b): z = T[(T.t >= a) & (T.t < b)]; q = z.groupby(z.t.dt.floor("D")).r.agg(["sum", "count"]); m = z.r.mean(); se = np.sqrt(((q["sum"] - m * q["count"]) ** 2).sum()) / max(len(z), 1); return dict(n=len(z), days=len(q), bps=round(1e4 * m, 1) if len(z) else None, win=round(100 * (z.r > 0).mean(), 1) if len(z) else None, t=round(m / se, 2) if len(z) > 5 else None)
if __name__ == "__main__":
    res = {}; W = U("2021-06-01"); Y = [U(f"{y}-09-24") for y in range(2021, 2026)]
    for venue, get, a in (("bybit", bybit, W), ("binance", binance, W), ("pre2020", binance, U("2020-01-01"))):
        rows = {(c, l): [] for c, l in ((.5, 0), (.75, 0), (1., 0), (.5, 1), (.75, 1), (1., 1))}
        for s in S:
            m = get(s, a, END if venue != "pre2020" else U("2021-09-24"))
            for k in rows: rows[k] += [(s, *x) for x in trades(m, *k)]
            del m; gc.collect(); print(venue, s, {k: len(v) for k, v in rows.items()}, flush=True)
        for (c, l), v in rows.items():
            T = pd.DataFrame(v, columns=["s", "t", "r", "kind", "d"]); T.to_parquet(H / f"trades_{venue}_{c}_{l}.parquet")
            if venue == "pre2020": print(venue, "c", c, "lag", l, table(T, U("2020-03-01"), Y[0]), flush=True); continue
            print(venue, "c", c, "lag", l, "ALL", table(T, Y[0], Y[4]), "| years", [(q["n"], q["bps"], q["t"]) for q in (table(T, Y[i], Y[i + 1]) for i in range(4))], "| exits", T[(T.t >= Y[0])].kind.value_counts().to_dict(), "| by coin", {s[:-4]: round(1e4 * g.r.mean(), 1) for s, g in T[T.t >= Y[0]].groupby("s")}, flush=True)
