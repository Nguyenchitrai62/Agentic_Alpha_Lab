"""All crypto perps, 4h: past-only inputs and scaled forward moves -> artifacts/kaggle_big/data/perps4h.npz (kept out of git)."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[4]; D = R / "data/raw/um_all_20261224"; H4 = 4 * 3600; HZ = (6, 18, 42, 84)
trad = set(pd.read_parquet(R / "data/raw/newsources_20261224/tradfi_list.parquet").s); stab = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "DAIUSDT", "BTCDOMUSDT", "DEFIUSDT", "BTCSTUSDT", "USD1USDT", "USDEUSDT", "XUSDUSDT", "PAXGUSDT", "XAUTUSDT"}
def load(p):
    b = pd.read_parquet(p).drop_duplicates("open_time").sort_values("open_time"); b = b[b.volume > 0].set_index("open_time").astype("float64"); g = pd.date_range(b.index[0], b.index[-1], freq="4h"); b = b.reindex(g); b["close"] = b["close"].ffill()
    for c in ("open", "high", "low"): b[c] = b[c].fillna(b["close"])
    return b.fillna(0.0)
def feats(b, btc):
    l, o = np.log(b.close), np.log(b.open); r = l.diff(); v = r.rolling(42, min_periods=30).std().clip(lower=1e-4); vl = r.rolling(360, min_periods=120).std().clip(lower=1e-4); lv = np.log(b.quote_volume + 1); z = lambda x, n: (x - x.rolling(n, min_periods=n // 2).mean()) / x.rolling(n, min_periods=n // 2).std().clip(lower=1e-6)
    rng = (b.high - b.low).clip(lower=1e-12); tb = (b.taker_quote / b.quote_volume.replace(0, np.nan)).fillna(.5) - .5
    x = pd.DataFrame({"r1": r / v, "r6": l.diff(6) / (v * 6 ** .5), "r42": l.diff(42) / (v * 42 ** .5), "r180": l.diff(180) / (vl * 180 ** .5), "d200": (l - l.rolling(1200, min_periods=360).mean()) / (vl * 1200 ** .5), "range": np.log(b.high / b.low + 1e-9) / v, "clv": (2 * b.close - b.high - b.low) / rng, "vol": np.log(v / vl), "volz": z(lv, 180), "tbr": 10 * tb, "tbrz": z(tb.rolling(6).mean(), 180), "trz": z(np.log(b.trades + 1), 180)})
    x["b1"], x["b42"], x["bvol"] = (btc[c].reindex(x.index) for c in ("r1", "r42", "vol")); y = np.full((len(b), 4), np.nan); oo = o.to_numpy()
    for k, h in enumerate(HZ): y[:len(b) - 1 - h, k] = (oo[1 + h:] - oo[1:len(b) - h]) / (v.to_numpy()[:len(b) - 1 - h] * h ** .5)
    return x.clip(-6, 6), np.clip(y, -4, 4)
btc = feats(load(D / "BTCUSDT_4h.parquet"), pd.DataFrame(columns=["r1", "r42", "vol"], dtype=float))[0]; N, X, Y, T, off = [], [], [], [], [0]
for p in sorted(D.glob("*USDT_4h.parquet")):
    s = p.name[:-11]
    if s in trad or s in stab: continue
    b = load(p)
    if len(b) < 540: continue
    x, y = feats(b, btc); x, y = x.iloc[180:], y[180:]; N.append(s); X.append(x.fillna(0.).to_numpy("float16")); Y.append(y.astype("float32")); T.append((x.index.view("int64") // 10 ** 9 // H4 if x.index.unit == "ns" else x.index.as_unit("s").view("int64") // H4)); off.append(off[-1] + len(x))
A = [int(pd.Timestamp(f"{y}-09-24", tz="UTC").timestamp()) // H4 for y in range(2021, 2026)]; O = R / "artifacts/kaggle_big/data"; O.mkdir(parents=True, exist_ok=True)
np.savez_compressed(O / "perps4h.npz", names=np.array(N), offsets=np.array(off), x=np.concatenate(X), y=np.concatenate(Y), t=np.concatenate(T).astype("int64"), anchors=np.array(A)); d = np.load(O / "perps4h.npz"); print(len(N), d["x"].shape, d["x"].dtype, "finite", np.isfinite(d["x"]).all(), "label sd", np.nanstd(d["y"], 0).round(2), (O / "perps4h.npz").stat().st_size // 10 ** 6, "MB; majors first bar", {s: str(pd.Timestamp(int(d["t"][off[N.index(s)]]) * H4, unit="s"))[:10] for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")})
