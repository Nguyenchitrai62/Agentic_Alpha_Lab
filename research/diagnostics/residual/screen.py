"""PLAN.md: 17 measures against the residual of the crash network, selection years only."""
import glob, json, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); D = {k: v for k, v in np.load(R / "artifacts/kaggle_crash/data/crash.npz").items() if k != "q"}; A = D["anchors"]; P = []
for a in range(4):
    x, y = (dict(np.load(R / f"artifacts/kaggle_crash/{d}/crash_{a}.npz")) for d in ("out", "seed2/out")); assert np.array_equal(x["T"], y["T"]); P.append(pd.DataFrame({"T": x["T"], "coin": x["coin"], "clock": x["clock"], "rung": x["rung"], "p": (x["seq"] + y["seq"]) / 2, "yr": a}))
m = D["coin"] < 5; F = pd.DataFrame({k: D[k][m] for k in ("T", "coin", "clock", "rung", "fill")}).assign(y=np.clip(D["y"][m], -6, 6)).merge(pd.concat(P), on=["T", "coin", "clock", "rung"], validate="1:1"); F["res"] = 0.
for a, g in F.groupby("yr"): b = np.polyfit(g.p, g.y, 1); F.loc[g.index, "res"] = g.y - np.polyval(b, g.p)
b0 = int(pd.Timestamp("2021-08-01", tz="UTC").timestamp()) // 60; N = int(A[4]) - b0 + 1500; E = F.fill.to_numpy() - b0; C = F.coin.to_numpy(); X = {}
def put(n, c, v): X.setdefault(n, np.full(len(F), np.nan))[C == c] = v[E[C == c]] if v.ndim == 1 else v
def grid(t, v, fill=None): x = np.full(N, np.nan); i = np.asarray(t, "int64") - b0; k = (i >= 0) & (i < N); x[i[k]] = np.asarray(v, float)[k]; return x if fill is None else pd.Series(x).ffill(limit=fill).to_numpy()
lag = lambda x, k: np.concatenate([np.full(k, np.nan), x[:-k]]); mins = lambda t: pd.DatetimeIndex(pd.to_datetime(t, utc=True)).as_unit("s").asi8 // 60; SZ = ["lt1k", "1k_10k", "10k_30k", "30k_100k", "100k_300k", "300k_1m", "1m_3m", "ge3m"]
def flow(folder, s):
    """1m arrays (buy, sell) by size, missing minutes = no trades where the file exists."""
    B, Q = np.zeros((N, 8)), np.zeros((N, 8)); have = np.zeros(N, bool)
    for f in sorted(glob.glob(str(R / f"data/raw/{folder}/{s}/*.parquet"))):
        y = "".join(ch for ch in Path(f).stem if ch.isdigit())[-8:] if folder.startswith("okx") else Path(f).stem.split("aggTrades-")[1].replace("-", ""); y = y[:4]
        if not "2021" <= y <= "2025": continue
        d = pd.read_parquet(f); i = mins(d.index) - b0; k = (i >= 0) & (i < N)
        if not k.any(): continue
        i = i[k]; have[i.min():i.max() + 1] = True
        for j, z in enumerate(SZ):
            for M, side in ((B, "buy"), (Q, "sell")):
                if f"{side}_{z}" in d: M[i, j] = d[f"{side}_{z}"].to_numpy(float)[k]
    return B, Q, have
rs = lambda v, n: pd.Series(v).rolling(n).sum().to_numpy()
for c, s in enumerate(S):
    d = pd.read_parquet(R / f"data/raw/um_metrics_20260926/{s}_metrics.parquet"); t = mins(d.create_time); oi, tp, rt = (grid(t, d[k], 15) for k in ("sum_open_interest", "sum_toptrader_long_short_ratio", "count_long_short_ratio")); o = np.log(np.where(oi > 0, oi, np.nan)); o5 = lag(o, 5)
    for n, k in (("1 oi15", 15), ("2 oi60", 60), ("3 oi240", 240)): put(n, c, o5 - lag(o5, k))
    t5 = lag(np.log(np.where(tp > 0, tp, np.nan)), 5); put("4 top60", c, t5 - lag(t5, 60)); r5 = lag(np.log(np.where(rt > 0, rt, np.nan)), 5); put("5 retail", c, r5 - pd.Series(r5).rolling(1440, min_periods=720).mean().to_numpy())
    B, Q, h = flow("aggflow_20260929_orders_1m", s); V = (B + Q).sum(1); nz = lambda x: np.where(x > 0, x, np.nan); ok = lambda v: lag(np.where(h, v, np.nan), 1); v15, v60 = rs(V, 15), rs(V, 60)
    put("6 big15", c, ok(rs((B - Q)[:, 4:].sum(1), 15) / nz(v15))); put("7 small15", c, ok(rs((B - Q)[:, :2].sum(1), 15) / nz(v15))); put("8 bigshare60", c, ok(rs((B + Q)[:, 4:].sum(1), 60) / nz(v60)))
    b, q, hs = flow("aggflow_spot_20260929_orders_1m", s); vs = (b + q).sum(1); put("9 spotnet15", c, lag(np.where(hs, rs((b - q).sum(1), 15) / nz(rs(vs, 15)), np.nan), 1)); ls = np.log(nz(rs(vs, 60)) / nz(v60)); put("10 spotshare60", c, lag(np.where(hs & h, ls - pd.Series(ls).rolling(1440, min_periods=720).mean().to_numpy(), np.nan), 1))
    b, q, hk = flow("okxflow_20260929_1m", s); put("11 okxnet15", c, lag(np.where(hk, rs((b - q).sum(1), 15) / nz(rs((b + q).sum(1), 15)), np.nan), 1)); del B, Q, b, q
    d = pd.read_parquet(R / f"data/raw/bookdepth_20261004/{s}_bookdepth_1m.parquet"); t = mins(d.ts) + 1; k = {n: np.log(np.where((x := grid(t, d[n], 5)) > 0, x, np.nan)) for n in ("bid_n1", "ask_n1", "bid_n5", "ask_n5")}  # a snapshot inside minute t counts from t + 1
    put("12 imb1", c, lag(k["bid_n1"] - k["ask_n1"], 1)); put("13 biddrop", c, lag(k["bid_n1"] - pd.Series(k["bid_n1"]).rolling(1440, min_periods=720).mean().to_numpy(), 1)); put("14 imb5", c, lag(k["bid_n5"] - k["ask_n5"], 1))
    d = pd.read_parquet(R / "data/raw/dvol_20260924/dvol_hourly.parquet"); v = grid(mins(d.avail_utc), d.dvol_close, 180); put("15 dvol24", c, np.log(v) - np.log(lag(v, 1440))); put("16 dvol", c, v)
    d = pd.read_parquet(R / "data/raw/bitfinex_20261004/bitfinex_margin_1h.parquet"); n = f"{s[:3]}_long"; v = lag(grid(mins(d.index), d[n], 180), 120) if n in d else np.full(N, np.nan); put("17 bfx24", c, np.log(np.where(v > 0, v, np.nan)) - np.log(np.where(lag(v, 1440) > 0, lag(v, 1440), np.nan))); print(s, "done", flush=True)
day = F.fill.to_numpy() // 1440; out = []
for n, x in X.items():
    G = F.assign(x=x, day=day); G = G[np.isfinite(G.x)]; u = G.groupby(["yr", "coin"]).x.rank(pct=True) - .5; w = G.groupby("yr").res.rank(pct=True) - .5; w -= w.groupby(G.yr).transform("mean"); u -= u.groupby(G.yr).transform("mean"); pr = u * w; e = pr.groupby(G.day).sum(); t = float(e.sum() / np.sqrt((e ** 2).sum())); ic = {2021 + int(a): round(float(u[G.yr == a].corr(w[G.yr == a])), 3) for a in sorted(G.yr.unique()) if (G.yr == a).sum() > 400}; lo, hi = G.res[u < -.3].mean(), G.res[u > .3].mean(); s_ = [np.sign(v) for v in ic.values()]; same = max(s_.count(1), s_.count(-1)); ok = abs(t) >= 3 and same >= (len(ic) if len(ic) < 4 else 3) and abs(hi - lo) >= .15
    out.append(dict(name=n, n=len(G), ic=ic, t=round(t, 2), low=round(float(lo), 3), high=round(float(hi), 3), passed=bool(ok))); print(f"{n:15s} fills {len(G):6d} IC {ic} t {t:+.2f} residual low fifth {lo:+.3f} high fifth {hi:+.3f} {'PASS' if ok else ''}", flush=True)
(Path(__file__).resolve().parent / "result.json").write_text(json.dumps(out, indent=1)); pd.DataFrame(X).assign(fill=F.fill, coin=F.coin, clock=F.clock, rung=F.rung, T=F["T"], y=F.y, p=F.p, res=F.res, yr=F.yr).to_parquet(Path(__file__).resolve().parent / "features.parquet")
