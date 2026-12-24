"""PLAN.md E (HOLD): data_crash.py at 15 / 45 / 105 minutes after each fill -> artifacts/kaggle_hold/data/hold.npz. Inputs end with the checkpoint minute."""
import gc, glob, re
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; MAJ = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); K = (2.5, 3., 3.5, 4., 5.); U = lambda x: pd.Timestamp(x, tz="UTC"); G = pd.date_range(U("2020-01-01"), U("2026-09-24"), freq="1min", inclusive="left"); T0 = G[0]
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
for si, s in enumerate(names):
    try: m = btcm if s == "BTCUSDT" else load(s)
    except Exception as e: print("skip", s, e); continue
    A = steps(m); o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); n0 = len(Y); lc = np.log(cl)
    for c in (range(4) if s in MAJ else (0, 2)):
        a, op, sg = ladder(m, c); tr = np.log(op) - np.log(np.roll(op, 42)); vr = sg / pd.Series(sg).rolling(1080, min_periods=360).median().to_numpy()
        for j, (i, o0, g) in enumerate(zip(a, op, sg)):
            if j < 400 or not np.isfinite(g) or g <= 0 or i < 11000 or not np.isfinite(o[i + 240 - 1]) or not np.isfinite(o[min(i + 240, len(o) - 1)]): continue
            L = l[i:i + 240]; w = np.flatnonzero(L[16:239] < o0 * (1 - K[0] * g) * (1 - 2e-4))
            if not len(w): continue
            for ki, k in enumerate(K):
                e = o0 * (1 - k * g); w = np.flatnonzero(L[16:239] < e * (1 - 2e-4))
                if not len(w): break
                f = 16 + int(w[0]); H, C5 = h[i:i + 240], cl[i:i + 240]; mk = np.arange(240); st = np.flatnonzero((mk > f) & (mk % 5 == 4) & (C5 < e * (1 - 4 * g))); st = st[0] if len(st) else 999; bk = np.flatnonzero(L[f:] < e * (1 - 8 * g)); bk = f + bk[0] if len(bk) else 999
                for mt in ((1., 1.5) if s in MAJ else ((1., 1.5)[(j + ki) % 2],)):
                    t = np.flatnonzero(H[f + 1:] > e * (1 + mt * g) * (1 + 2e-4)); t = f + 1 + t[0] if len(t) else 999; x = min(t, st, bk)
                    if x == 999: r, u = o[i + 240] / e - 1 - .00095, 239
                    elif bk <= min(t, st): r, u = (e * (1 - 8 * g) + L[bk]) / 2 / e - 1 - .00075, bk
                    elif st < t: r, u = o[i + st + 1] / e - 1 - .00095, st
                    else: r, u = mt * g - .0004, t
                    if not np.isfinite(r): continue
                    for dt in (15, 45, 105):
                        q0 = f + dt
                        if q0 >= u or q0 > 234: break
                        E = i + q0 + 1; now = o[E] / e - 1 - .00095
                        if not np.isfinite(now): continue
                        keep = r - (1e-4 if settle[E:i + u + 2].any() else 0.); sc = np.array([1 / (g / 240 ** .5), 1 / (g / 240 ** .5), 1, 1], "float32"); q = np.concatenate([np.concatenate([five(A, E - 60, 36), A[E - 60:E]]) * sc, np.concatenate([five(BS, E - 60, 36), BS[E - 60:E]]) * sc], 1); SQ.append(np.clip(q, -20, 20).astype("float16"))
                        TB.append([k, np.log(g), vr[j], tr[j] / g / 6.5, (q0 + 1) / 240, np.sin(2 * np.pi * G[E].hour / 24), np.cos(2 * np.pi * G[E].hour / 24), (cl[E - 1] / e - 1) / g, float(FL[c][E - 1]), (btcret[E - 1] - btcret[i]) / g, (lc[E - 1] - lc[E - 6]) / g, (lc[E - 1] - lc[E - 31]) / g, (lc[E - 1] - lc[E - 1441]) / g, float(s in MAJ), c, mt, dt / 240]); Y.append((keep - now) / g); META.append((si, c, j, ki, i, E, i + u, int(mt * 10), dt))
    print(s, len(Y) - n0, flush=True); del A, o, h, l, cl, lc
    if s != "BTCUSDT": del m
    gc.collect()
O = R / "artifacts/kaggle_hold/data"; O.mkdir(parents=True, exist_ok=True); Q = np.stack(SQ); M = np.array(META, "int64"); b = int(T0.timestamp()) // 60; np.savez_compressed(O / "hold.npz", q=Q, tab=np.nan_to_num(np.clip(np.array(TB, "float32"), -50, 50)), y=np.array(Y, "float32"), coin=M[:, 0], clock=M[:, 1], rung=M[:, 3], T=M[:, 4] + b, fill=M[:, 5] + b, exit=M[:, 6] + b, tp=M[:, 7], dt=M[:, 8], names=np.array(names), anchors=np.array([int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)]))
print("checkpoints", len(Y), Q.shape, (O / "hold.npz").stat().st_size // 10 ** 6, "MB; mean net in sigma", round(float(np.mean(Y)), 4))
