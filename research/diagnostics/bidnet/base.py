"""PLAN.md step 0: bids renewed every 15 minutes at d sigma below the last close, majors, Bybit, selection years."""
import gc
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); U = lambda x: pd.Timestamp(x, tz="UTC"); G = pd.date_range(U("2021-06-01"), U("2025-09-24"), freq="1min", inclusive="left"); b0 = int(G[0].timestamp()) // 60; Y = [int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)]; out = []; N = len(G); HZ = 240
for si, s in enumerate(S):
    m = pd.read_parquet(R / f"data/raw/bybit_linear_1m_20261004/{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); m["open_time"] = pd.to_datetime(m["open_time"], unit="ms", utc=True); m = m.drop_duplicates("open_time").set_index("open_time").reindex(G); o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); del m
    a = np.arange(0, N, 240); sg4 = pd.Series(o[a]).pct_change(fill_method=None).rolling(360, min_periods=300).std().to_numpy(); sg = np.repeat(sg4, 240)[:N]; q = np.arange(max(15, Y[0] - b0), N - HZ - 20, 15); ref = cl[q - 1]; g = sg[q]; L15 = np.stack([l[q + k] for k in range(1, 15)], 1)
    for d in (1., 1.5, 2., 2.5, 3., 4.):
        e = ref * (1 - d * g); hit = (L15 < (e * (1 - 2e-4))[:, None]); w = np.flatnonzero(hit.any(1) & np.isfinite(g)); busy = {t: -1 for t in (.5, 1., 1.5)}
        for i in w:
            f = q[i] + 1 + int(np.argmax(hit[i])); E, z = e[i], g[i]; Lo, Hi, C = l[f:f + HZ], h[f:f + HZ], cl[f:f + HZ]; mk = np.arange(f, f + HZ); st = np.flatnonzero((mk % 5 == 4) & (C < E * (1 - 4 * z)) & (mk > f)); st = st[0] if len(st) else 10 ** 6; bk = np.flatnonzero(Lo < E * (1 - 8 * z)); bk = bk[0] if len(bk) else 10 ** 6
            for tp in (.5, 1., 1.5):
                if f <= busy[tp]: continue
                t = np.flatnonzero(Hi[1:] > E * (1 + tp * z) * (1 + 2e-4)); t = 1 + t[0] if len(t) else 10 ** 6; x = min(t, st, bk)
                if x == 10 ** 6: r, u = o[f + HZ] / E - 1 - .00095, HZ
                elif bk <= min(t, st): r, u = (E * (1 - 8 * z) + Lo[bk]) / 2 / E - 1 - .00075, bk
                elif st < t: r, u = (o[f + st + 1] + l[f + st + 1]) / 2 / E - 1 - .00075, st + 1
                else: r, u = tp * z - .0004, t
                r -= 1e-4 * ((f + b0 + u) // 480 - (f + b0) // 480); busy[tp] = f + u
                if np.isfinite(r): out.append((si, d, tp, f + b0, np.clip(r / z, -9, 9), r * 1e4))
    del o, h, l, cl; gc.collect(); print(s, len(out), flush=True)
D = pd.DataFrame(out, columns="coin d tp f s bps".split()); D["yr"] = np.searchsorted(Y, D.f, side="right") + 2020; D["day"] = D.f // 1440
for (d, tp), g in D.groupby(["d", "tp"]): e = (g.s - g.s.mean()).groupby(g.day).sum(); print(f"{d} sigma below, target {tp}: fills {len(g):6d} days {g.day.nunique():4d} win {(g.s > 0).mean():.0%} mean {g.s.mean():+.3f} sigma {g.bps.mean():+6.1f} bps t {g.s.mean() / (np.sqrt((e ** 2).sum()) / len(g)):+.1f} | by year", [(int(y), len(x), round(float(x.s.mean()), 3)) for y, x in g.groupby("yr")], "| 2021-22", round(float(g[g.yr < 2023].s.mean()), 3))
