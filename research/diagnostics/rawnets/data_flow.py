"""PLAN.md FLOW: 15-minute inputs of the five majors -> artifacts/kaggle_flow/data/flow15.npz"""
import gc, glob
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); U = lambda x: pd.Timestamp(x, tz="UTC"); HZ = (96, 288, 672, 1344); B = ["lt1k", "1k_10k", "10k_30k", "30k_100k", "100k_300k", "300k_1m", "1m_3m", "ge3m"]
def load(s):
    d = R / ("data/raw/btc_intraday_20260924" if s == "BTCUSDT" else "data/raw/majors_intraday_20260924"); p = []
    for f in sorted(d.glob("klines_1m_20*.parquet" if s == "BTCUSDT" else f"{s}_1m_20*.parquet")):
        if int(f.stem[-4:]) < 2020: continue
        m = pd.read_parquet(f, columns=["open_time", "open", "high", "low", "close"]); m["open_time"] = pd.to_datetime(m["open_time"], utc=True); m = m.drop_duplicates("open_time").set_index("open_time").sort_index(); p.append(m.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last"})); del m
    p = pd.concat(p); p = p.groupby(level=0).agg({"open": "first", "high": "max", "low": "min", "close": "last"}); q, last = [], None
    for f in sorted(glob.glob(str(R / f"data/raw/aggflow_20260929_orders_1m/{s}/*.parquet"))):
        x = pd.read_parquet(f).astype("float64")
        if last is not None: x = x[x.index > last]
        if not len(x): continue
        last = x.index.max(); q.append(x.resample("15min").sum())
    f = pd.concat(q).groupby(level=0).sum(); g = pd.date_range(max(p.index[0], f.index[0]).ceil("4h"), min(p.index[-1], f.index[-1], U("2026-09-24") - pd.Timedelta("15min")), freq="15min"); p, f = p.reindex(g), f.reindex(g).fillna(0.); p["close"] = p["close"].ffill()
    for c in ("open", "high", "low"): p[c] = p[c].fillna(p["close"])
    return p, f
def feats(p, f, btc):
    l, o = np.log(p.close), np.log(p.open); r = l.diff(); v = r.rolling(672, min_periods=336).std().clip(lower=1e-5); buy, sell = (f[[f"{k}_{b}" for b in B]].to_numpy() for k in ("buy", "sell")); tot = pd.Series((buy + sell).sum(1), p.index); av = tot.rolling(2880, min_periods=960).mean().clip(lower=1.); net = buy - sell; x = {"r": r / v, "rng": np.log(p.high / p.low + 1e-12) / v}
    for i, n in enumerate(("t1", "t2", "t3", "t4")): x[n] = pd.Series(net[:, 2 * i:2 * i + 2].sum(1), p.index) / av * 5
    nb, ns = (f[[f"{k}_{b}" for b in B]].to_numpy() for k in ("nb", "ns")); im = lambda a, b: pd.Series((a - b) / np.maximum(a + b, 1.), p.index); x["vol"] = np.log(tot / av + 1e-3); x["cs"] = im(nb[:, :4].sum(1), ns[:, :4].sum(1)) * 2; x["cl"] = im(nb[:, 4:].sum(1), ns[:, 4:].sum(1)); x["lv"] = np.log(v / r.rolling(8640, min_periods=2880).std().clip(lower=1e-5))
    x = pd.DataFrame(x)
    for c in ("r", "t1", "t2", "t3", "t4"): x["b_" + c] = x[c] if btc is None else btc[c].reindex(x.index)
    oo, vv = o.to_numpy(), (v * 4).to_numpy(); y = np.full((len(p), 4), np.nan)
    for k, h in enumerate(HZ): y[:len(p) - 1 - h, k] = (oo[1 + h:] - oo[1:len(p) - h]) / (vv[:len(p) - 1 - h] * (h / 16) ** .5)
    return x.clip(-6, 6), np.clip(y, -4, 4).astype("float32")
btc = feats(*load("BTCUSDT"), None)[0][["r", "t1", "t2", "t3", "t4"]]; gc.collect(); N, X, Y, T, off = [], [], [], [], [0]
for s in S:
    p, f = load(s); x, y = feats(p, f, btc); x, y = x.iloc[2880:], y[2880:]; N.append(s); X.append(x.fillna(0.).to_numpy("float16")); Y.append(y); T.append(x.index.as_unit("s").asi8 // 900); off.append(off[-1] + len(x)); print(s, x.shape, x.index[0], x.index[-1], flush=True); del p, f, x; gc.collect()
O = R / "artifacts/kaggle_flow/data"; O.mkdir(parents=True, exist_ok=True); A = [int(U(f"{y}-09-24").timestamp()) // 900 for y in range(2021, 2026)]
np.savez_compressed(O / "flow15.npz", names=np.array(N), offsets=np.array(off), x=np.concatenate(X), y=np.concatenate(Y), t=np.concatenate(T).astype("int64"), anchors=np.array(A)); print((O / "flow15.npz").stat().st_size // 10 ** 6, "MB", np.nanstd(np.concatenate(Y), 0).round(2))
