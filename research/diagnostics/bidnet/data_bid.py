"""PLAN.md, BIDNET: rawnets/data_crash.py for bids renewed every 15 minutes at d sigma below the last close -> artifacts/kaggle_bid/data/fills.npz. data_bid.py [coins, for a check]"""
import gc, glob, re, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; MAJ = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); K = (1., 1.5, 2., 3.); TP = (.5, 1., 1.5); U = lambda x: pd.Timestamp(x, tz="UTC"); G = pd.date_range(U("2020-01-01"), U("2026-09-24"), freq="1min", inclusive="left"); T0 = G[0]
D = [R / "data/raw/btc_intraday_20260924", R / "data/raw/majors_intraday_20260924", R / "data/raw/alts_intraday_20260926", R / "data/raw/alts2020_intraday_20260930"]
def files(s): return sorted(D[0].glob("klines_1m_20*.parquet")) if s == "BTCUSDT" else next((f for d in D[1:] if (f := sorted(d.glob(f"{s}_1m_20*.parquet")))), [])
def load(s):
    p = []
    for f in files(s):
        if int(f.stem[-4:]) < 2020: continue
        c = pd.read_parquet(f); q = next((k for k in ("quote_volume", "quote_asset_volume", "volume") if k in c), None); tk = next((k for k in ("taker_buy_quote_volume", "taker_buy_quote", "taker_quote") if k in c), None); m = c[["open_time", "open", "high", "low", "close"]].copy(); m["q"] = c[q].astype(float) if q else 0.; m["tk"] = c[tk].astype(float) if tk else np.nan; m["open_time"] = pd.to_datetime(m["open_time"], utc=True); p.append(m); del c
    m = pd.concat(p).drop_duplicates("open_time").set_index("open_time").astype("float32"); return m.reindex(G)
def steps(m):  # per-minute channels, scaled later
    l = np.log(m["close"].to_numpy("float64")); r = np.diff(l, prepend=np.nan); rg = np.log(m["high"].to_numpy("float64") / m["low"].to_numpy("float64")); q = m["q"].to_numpy("float64"); av = pd.Series(q).rolling(10080, min_periods=1440).mean().to_numpy(); tb = np.where(q > 0, m["tk"].to_numpy("float64") / np.maximum(q, 1e-9) - .5, 0.); return np.nan_to_num(np.stack([r, rg, np.log(q / np.maximum(av, 1e-9) + .05), np.nan_to_num(tb) * 4], 1)).astype("float32")
def five(a, e, n):  # n five-minute steps ending at minute e (exclusive)
    z = a[e - 5 * n:e].reshape(n, 5, 4); return np.concatenate([z[:, :, :1].sum(1), z[:, :, 1:2].max(1), z[:, :, 2:].mean(1)], 1)
btcm = load("BTCUSDT"); BS = steps(btcm); names = list(MAJ) + sorted({re.sub(r"_1m_20.*", "", Path(f).name) for d in D[2:] for f in glob.glob(str(d / "*_1m_20*.parquet"))} - set(MAJ)); print(len(names), "coins", flush=True)
def ladder(m, c):
    """4h opens on clock c, sigma of the last 360 returns known at the open."""
    o = m["open"].to_numpy("float64"); a = np.arange(c * 60, len(o) - 240, 240); op = o[a]; s = pd.Series(op).pct_change().rolling(360, min_periods=360).std().to_numpy(); return a, op, s
FL = {}  # majors already 2.5 sigma below their open, per clock and minute
for s in MAJ:
    m = btcm if s == "BTCUSDT" else load(s); cl = m["close"].to_numpy("float64")
    for c in range(4):
        a, op, sg = ladder(m, c); x = np.zeros(len(G), "int8")
        for i, o, g in zip(a, op, sg):
            if np.isfinite(g): x[i:i + 240] = cl[i:i + 240] < o * (1 - 2.5 * g)
        FL[c] = FL.get(c, 0) + x
    if s != "BTCUSDT": del m
SQ, TB, Y, META = [], [], [], []; btcret = np.log(btcm["close"].to_numpy("float64")); settle = (np.arange(len(G)) % 480 == 0)
for si, s in enumerate(names[:int(sys.argv[1])] if len(sys.argv) > 1 else names):
    try: m = btcm if s == "BTCUSDT" else load(s)
    except Exception as e: print("skip", s, e); continue
    A = steps(m); o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); n0 = len(Y); lc = np.log(cl)
    a, op, sg = ladder(m, 0); tr = np.log(op) - np.log(np.roll(op, 42)); vr = sg / pd.Series(sg).rolling(1080, min_periods=360).median().to_numpy(); fl = FL[0]
    q0 = np.arange(400 * 240, len(o) - 270, 15); jj = q0 // 240; ref = cl[q0 - 1]; gg = sg[jj]; L15 = np.stack([l[q0 + k] for k in range(1, 15)], 1)
    for ki, k in enumerate(K):
        ee = ref * (1 - k * gg)
        with np.errstate(invalid="ignore"): hit = L15 < (ee * (1 - 2e-4))[:, None]
        free = -1
        for z in np.flatnonzero(hit.any(1) & np.isfinite(gg) & (gg > 0)):
            f = int(q0[z]) + 1 + int(np.argmax(hit[z])); e, g, j = ee[z], gg[z], jj[z]
            if f <= free or not np.isfinite(o[f + 240]) or not np.isfinite(vr[j]) or not np.isfinite(cl[f - 1]) or not np.isfinite(cl[f - 245]): continue
            Lo, Hi, C5 = l[f:f + 240], h[f:f + 240], cl[f:f + 240]; mk = np.arange(f, f + 240); st = np.flatnonzero((mk > f) & (mk % 5 == 4) & (C5 < e * (1 - 4 * g))); st = st[0] if len(st) else 10 ** 6; bk = np.flatnonzero(Lo < e * (1 - 8 * g)); bk = bk[0] if len(bk) else 10 ** 6; res, us = [], []
            for tp in TP:
                t = np.flatnonzero(Hi[1:] > e * (1 + tp * g) * (1 + 2e-4)); t = 1 + t[0] if len(t) else 10 ** 6; x = min(t, st, bk)
                if x == 10 ** 6: r, u = o[f + 240] / e - 1 - .00095, 240
                elif bk <= min(t, st): r, u = (e * (1 - 8 * g) + Lo[bk]) / 2 / e - 1 - .00075, bk
                elif st < t: r, u = (o[f + st + 1] + l[f + st + 1]) / 2 / e - 1 - .00075, st + 1
                else: r, u = tp * g - .0004, t
                r -= 1e-4 * settle[f + 1:f + u + 1].sum(); res.append(r / g); us.append(u)
            if not np.isfinite(res).all(): continue
            free = f + us[1]; E = f; o0 = op[j]; i = int(a[j]); sc = np.array([1 / (g / 240 ** .5), 1 / (g / 240 ** .5), 1, 1], "float32"); q = np.concatenate([np.concatenate([five(A, E - 60, 36), A[E - 60:E]]) * sc, np.concatenate([five(BS, E - 60, 36), BS[E - 60:E]]) * sc], 1); SQ.append(np.clip(q, -20, 20).astype("float16"))
            TB.append([k, np.log(g), vr[j], tr[j] / g / 6.5, (f - q0[z]) / 15, np.sin(2 * np.pi * G[E].hour / 24), np.cos(2 * np.pi * G[E].hour / 24), (cl[E - 1] / o0 - 1) / g, float(fl[E - 1]), (btcret[E - 1] - btcret[i]) / g, (lc[E - 1] - lc[E - 6]) / g, (lc[E - 1] - lc[E - 31]) / g, (lc[E - 1] - lc[E - 1441]) / g, float(s in MAJ), 0]); Y.append(res); META.append((si, 0, j, ki, int(q0[z]), E, f + max(us)))
    print(s, len(Y) - n0, flush=True); del A, o, h, l, cl, lc
    if s != "BTCUSDT": del m
    gc.collect()
O = R / "artifacts/kaggle_bid/data"; O.mkdir(parents=True, exist_ok=True); Q = np.stack(SQ); M = np.array(META, "int64"); b = int(T0.timestamp()) // 60; np.savez_compressed(O / "fills.npz", q=Q, tab=np.nan_to_num(np.clip(np.array(TB, "float32"), -50, 50)), y=np.array(Y, "float32"), coin=M[:, 0], clock=M[:, 1], rung=M[:, 3], T=M[:, 4] + b, fill=M[:, 5] + b, exit=M[:, 6] + b, names=np.array(names), anchors=np.array([int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)]))
print("fills", len(Y), Q.shape, (O / "fills.npz").stat().st_size // 10 ** 6, "MB; mean net in sigma", np.mean(Y, 0).round(4))
