"""PLAN.md. run.py build | score"""
import gc, sys, time
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parent; KS = (2., 2.5, 3., 3.5, 4., 5.); V = {"now": (1., 4., 0), "tp 0.5": (.5, 4., 0), "tp 1.5": (1.5, 4., 0), "tp 2": (2., 4., 0), "tp none": (99., 4., 0), "stop 2": (1., 2., 0), "stop 6": (1., 6., 0), "backstop only": (1., 99., 0), "hold +4 h": (1., 4., 240), "hold +8 h": (1., 4., 480)}
def build():
    src = (R / "research/diagnostics/rawnets/data_crash.py").read_text(encoding="utf-8"); ns = {"__file__": str(R / "research/diagnostics/rawnets/data_crash.py")}; exec(compile(src[:src.index("def steps(m)")], "loader", "exec"), ns); load, G = ns["load"], ns["G"]; b0 = int(G[0].timestamp()) // 60; names = [str(x) for x in np.load(R / "artifacts/kaggle_crash/data/crash.npz")["names"]]; i0 = int(pd.Timestamp("2021-09-24", tz="UTC").timestamp()) // 60 - b0; out = []; t0 = time.time()
    for si, s in enumerate(names):
        try: m = load(s)
        except Exception as e: print("skip", s, e); continue
        o, h, l, cl = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close")); del m; N = len(o)
        for c in range(4) if si < 5 else (0, 2):
            a = np.arange(c * 60, N - 240, 240); op = o[a]; sg = pd.Series(op).pct_change(fill_method=None).rolling(360, min_periods=360).std().to_numpy()
            for i, p0, g in zip(a, op, sg):
                if i < i0 or not np.isfinite(g) or g <= 0 or i + 721 >= N or not np.isfinite(o[i + 720]): continue
                L = l[i:i + 239]
                if not np.nanmin(L[16:]) < p0 * (1 - KS[0] * g) * (1 - 2e-4): continue
                Lx, Hx, Cx, Ox = l[i:i + 721], h[i:i + 721], cl[i:i + 721], o[i:i + 721]; mk = np.arange(721)
                for r, k in enumerate(KS):
                    e = p0 * (1 - k * g); w = np.flatnonzero(L[16:] < e * (1 - 2e-4))
                    if not len(w): break
                    f = 16 + int(w[0]); row = [si, c, i + b0, r, i + f + b0]; q = lambda x: x[0] if len(x) else 10 ** 6; bk = q(np.flatnonzero(Lx[f:] < e * (1 - 8 * g))) + f; tt = {}; ss = {}
                    for tp, st, ex in V.values():
                        if tp not in tt: tt[tp] = q(np.flatnonzero(Hx[f + 1:] > e * (1 + tp * g) * (1 + 2e-4))) + f + 1 if tp < 9 else 10 ** 6
                        if st not in ss: ss[st] = q(np.flatnonzero((mk > f) & (mk % 5 == 4) & (Cx < e * (1 - st * g)))) if st < 9 else 10 ** 6
                        E = 240 + ex; t, z = tt[tp], ss[st]; x = min(t, z, bk)
                        if x >= E: y, u = Ox[E] / e - 1 - .00095, E - 1
                        elif bk <= min(t, z): y, u = (e * (1 - 8 * g) + Lx[bk]) / 2 / e - 1 - .00075, bk
                        elif z < t: y, u = (Ox[z + 1] + Lx[z + 1]) / 2 / e - 1 - .00075, z
                        else: y, u = tp * g - .0004, t
                        row.append(np.clip((y - 1e-4 * ((i + b0 + u + 1) // 480 - (i + b0 + f) // 480)) / g, -6, 6))
                    out.append(row)
        del o, h, l, cl; gc.collect()
        if si % 10 == 0: print(si, s, len(out), f"{time.time() - t0:.0f}s", flush=True)
    pd.DataFrame(out, columns=["coin", "clock", "T", "rung", "fill", *V]).astype({v: "float32" for v in V}).to_parquet(H / "fills.parquet"); print("fills", len(out), f"{time.time() - t0:.0f}s")
def score():
    D = pd.read_parquet(H / "fills.parquet").dropna(); A = [int(pd.Timestamp(f"{y}-09-24", tz="UTC").timestamp()) // 60 for y in range(2021, 2026)]; D["yr"] = np.searchsorted(A, D["T"], side="right") - 1; D["day"] = D.fill // 1440
    def st(x, d): e = x.groupby(d).sum(); return x.mean(), e.sum() / np.sqrt((e ** 2).sum())
    for n, g in (("72 other coins", D[D.coin >= 5]), ("five majors", D[D.coin < 5])):
        print("==", n, len(g), "fills"); q = g[g.rung >= 1]
        for r, k in enumerate(KS): z = g[g.rung == r]; print(f"   depth {k}: mean by year {z.groupby('yr').now.mean().round(3).tolist()} all {z.now.mean():+.3f} fills {len(z)}")
        m, t = st(q.now, q.day); print(f"   ladder 2.5-5 as it is: {m:+.4f} sigma, t {t:+.1f}, win {(q.now > 0).mean():.0%}")
        for v in list(V)[1:]:
            d = q[v] - q["now"]; s = q.yr < 4; m, t = st(d[s], q.day[s]); y = d.groupby(q.yr).mean(); ok = m > 0 and t >= 3 and (y > 0).all(); print(f"   {v:14s} gain {m:+.4f} t {t:+.1f} by year {y[:4].round(3).tolist()} last year {y[4]:+.3f} | win {(q[v] > 0).mean():.0%} level {q[v].mean():+.4f} {'PASS' if ok else ''}")
{"build": build, "score": score}[sys.argv[1]]()
