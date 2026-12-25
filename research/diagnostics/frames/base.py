"""PLAN.md: base rates of the ladder by bar length, selection years only."""
import gc
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); K = (2.5, 3., 3.5, 4., 5.); U = lambda x: pd.Timestamp(x, tz="UTC"); G = pd.date_range(U("2021-06-01"), U("2025-09-24"), freq="1min", inclusive="left"); b0 = int(G[0].timestamp()) // 60; Y = [int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)]; out = []
for si, s in enumerate(S):
    m = pd.read_parquet(R / f"data/raw/bybit_linear_1m_20261004/{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); m["open_time"] = pd.to_datetime(m["open_time"], unit="ms", utc=True); m = m.set_index("open_time").reindex(G); o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); del m
    for B in (60, 120, 240, 480, 1440):
        n = 60 * 1440 // B; st0 = max(1, B * 16 // 240)
        for c in range(B // 60):
            a = np.arange(c * 60, len(o) - B - 1, B); op = o[a]; sg = pd.Series(op).pct_change(fill_method=None).rolling(n, min_periods=int(n * .8)).std().to_numpy()
            for i, o0, g in zip(a, op, sg):
                if not np.isfinite(g) or g <= 0 or i + b0 < Y[0] or not np.isfinite(o[i + B]): continue
                L = l[i:i + B]
                if not L[st0:B - 1].min() < o0 * (1 - K[0] * g) * (1 - 2e-4): continue
                X, C5 = h[i:i + B], cl[i:i + B]; mk = np.arange(B)
                for r, k in enumerate(K):
                    e = o0 * (1 - k * g); w = np.flatnonzero(L[st0:B - 1] < e * (1 - 2e-4))
                    if not len(w): break
                    f = st0 + int(w[0]); t = np.flatnonzero(X[f + 1:] > e * (1 + g) * (1 + 2e-4)); t = f + 1 + t[0] if len(t) else 10 ** 6; q = np.flatnonzero((mk > f) & (mk % 5 == 4) & (C5 < e * (1 - 4 * g))); q = q[0] if len(q) else 10 ** 6; bk = np.flatnonzero(L[f:] < e * (1 - 8 * g)); bk = f + bk[0] if len(bk) else 10 ** 6; x = min(t, q, bk)
                    if x == 10 ** 6: y, u = o[i + B] / e - 1 - .00095, B - 1
                    elif bk <= min(t, q): y, u = (e * (1 - 8 * g) + L[bk]) / 2 / e - 1 - .00075, bk
                    elif q < t: y, u = o[i + q + 1] / e - 1 - .00095, q
                    else: y, u = g - .0004, t
                    y -= 1e-4 * ((i + b0 + u + 1) // 480 - (i + b0 + f) // 480)
                    if np.isfinite(y): out.append((B, si, i + b0 + f, r, y / g, y * 1e4))
    del o, h, l, cl; gc.collect(); print(s, len(out), flush=True)
D = pd.DataFrame(out, columns=["bar", "coin", "fill", "rung", "s", "bps"]); D["s"] = D.s.clip(-6, 6); D["yr"] = np.searchsorted(Y, D.fill, side="right") + 2020; D["day"] = D.fill // 1440
for B, g in D.groupby("bar"):
    e = (g.s - g.s.mean()).groupby(g.day).sum(); print(f"bar {B:4d} min: fills {len(g):6d} days {g.day.nunique():4d} | all years {g.s.mean():+.3f} sigma ({g.bps.mean():+.1f} bps) t {g.s.mean() / (np.sqrt((e ** 2).sum()) / len(g)):+.1f} | by year", {int(y): (len(q), q.day.nunique(), round(float(q.s.mean()), 3), round(float(q.bps.mean()), 1)) for y, q in g.groupby("yr")}, flush=True)
