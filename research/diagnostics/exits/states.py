"""PLAN.md step 0: best / worst point of the trend positions next to blind ones, and what a position still earns given its state. Selection years only."""
from pathlib import Path
import pickle
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; Y = [pd.Timestamp(f"{y}-09-24", tz="UTC") for y in range(2021, 2026)]; EX = {"book_close", "book_stop", "book_tp"}; POS, BAR, BL = [], [], []; rng = np.random.default_rng(0)
for k in range(4):
    d = pickle.load(open(R / f"artifacts/exits_{k}.pkl", "rb")); T, C, O, H, L = d["idx"], d["cols"], d["O"].astype(float), d["H"].astype(float), d["L"].astype(float); at = pd.DatetimeIndex(T); rec = {}
    for i, a, pos, w, tg, sg, sd, s4, op, up, bars, act in d["rec"]: rec[(i, a)] = (pos, w, tg, sg, sd, up, bars, act)
    mv = np.full_like(O, np.nan); mv[6:] = O[6:] / O[:-6] - 1; b4 = np.full(len(O), np.nan); b4[1:] = O[1:, C.index("BTCUSDT")] / O[:-1, C.index("BTCUSDT")] - 1
    for s, a in ((s, C.index(s)) for s in C):
        op = None
        for e in sorted((e for e in d["ev"] if e["symbol"] == s and (e["kind"] == "book_fill" or e["kind"] in EX)), key=lambda e: e["t"]):
            if e["kind"] == "book_fill": op = e; continue
            if op is None: continue
            side = 1 if op["side"] == "buy" else -1; i0, i1 = (int(at.searchsorted(x["t"], side="right")) - 1 for x in (op, e)); sd = abs(op["sl"] / op["price"] - 1) / 4; sd = sd if sd > 0 else np.nan; p0, p1 = op["price"], e["price"]; yr = int(np.searchsorted(Y, op["t"], side="right")) - 1
            r = side * (p1 / p0 - 1); hi, lo = (H[i0 + 1:i1, a], L[i0 + 1:i1, a]) if i1 > i0 + 1 else (np.array([]), np.array([])); f, g = (hi, lo) if side > 0 else (lo, hi); best = max([r, 0] + list(side * (f / p0 - 1))); worst = min([r, 0] + list(side * (g / p0 - 1)))
            pid = len(POS); q = rec.get((i0 + 1, a)); sd = q[4] if q else np.nan; op_ = op; op = None
            if not (0 <= yr < 4) or not np.isfinite(sd): continue
            POS.append((k, a, yr, i1 - i0, sd, r / sd, best / sd, worst / sd, r - .00055 - .0002, e["kind"], side)); run = 0.
            for i in range(i0 + 1, i1 + 1):
                q = rec.get((i, a))
                if q is None: continue
                now = side * (O[i, a] / p0 - 1) / sd; run = max(run, now, *( [side * ((H if side > 0 else L)[i - 1, a] / p0 - 1) / sd] if i - 1 > i0 else [])); oth = np.nanmean([mv[i, b] for b in range(5) if b != a]) * side / sd
                BAR.append((k, pid, yr, now, run, q[3] * side, abs(q[2]), q[1], oth, b4[i] * side / sd * 1., i - i0, side * (p1 / O[i, a] - 1) / sd, q[7]))
            n = max(i1 - i0, 1)
            for _ in range(10):
                j = int(rng.integers(200, len(O) - n - 1)); sb = int(rng.choice([-1, 1])); z = O[j, a]
                if not np.isfinite(z) or not np.isfinite(O[j + n, a]): continue
                hh, ll = H[j:j + n, a], L[j:j + n, a]; F, W = (hh, ll) if sb > 0 else (ll, hh); fv, av = sb * (F / z - 1) / sd, sb * (W / z - 1) / sd; end = sb * (O[j + n, a] / z - 1) / sd; o = [max(0, fv.max()), min(0, av.min()), end]
                for tp in (.15, .3, .6):
                    x = np.flatnonzero(fv > tp); st = np.flatnonzero(av < -3); x = x[0] if len(x) else 10 ** 6; st = st[0] if len(st) else 10 ** 6; o.append((tp if x < st else -3 if st < 10 ** 6 else end) - (.0004 if x < st else .00075) / sd)
                BL.append(o)
P = pd.DataFrame(POS, columns="clock coin yr bars sd r best worst net kind side".split()); B = pd.DataFrame(BAR, columns="clock pid yr now run sig tg w oth btc age rem act".split()); L_ = np.array(BL)
print("trend positions", len(P), "median hold, h", 4 * P.bars.median(), "| in daily sigma: mean result", round(P.r.mean(), 3), "win", f"{(P.net > 0).mean():.1%}"); f = P[P.net <= 0]
for x in (.1, .25, .5, 1.): print(f"reached +{x} sigma at some time: trend {(P.best >= x).mean():.0%}, blind {(L_[:, 0] >= x).mean():.0%} | the losing trend positions {(f.best >= x).mean():.0%} | fell to -{x}: all {(P.worst <= -x).mean():.0%}, winners {(P[P.net > 0].worst <= -x).mean():.0%}")
print("blind, held as long: mean", round(L_[:, 2].mean(), 3)); [print(f"blind with take-profit {tp} sigma, stop 3: win {(L_[:, 3 + i] > 0).mean():.0%}, mean net {L_[:, 3 + i].mean():+.3f} sigma") for i, tp in enumerate((.15, .3, .6))]
def show(n, m):
    g = B[m]
    if len(g) < 60: print(f"{n:58s} too few ({len(g)})"); return
    x = g.rem; e = (x - x.mean()).groupby([g.clock, g.pid]).sum(); t = x.mean() / (np.sqrt((e ** 2).sum()) / len(g)); y = g.groupby("yr").rem.mean().round(2); print(f"{n:58s} bars {len(g):6d} positions {len(e):5d} remaining {x.mean():+.3f} t {t:+.1f} years {y.tolist()}", "<-- candidate" if x.mean() < -.1 and t <= -2 and (y < 0).sum() >= 3 else "")
gb = (B.run - B.now) / B.run.clip(lower=1e-9); A = pd.Series(True, B.index); show("every open bar", A)
for a, b in ((-9, -1), (-1, -.5), (-.5, 0), (0, .5), (.5, 1.5), (1.5, 99)): show(f"profit now {a} .. {b}", (B.now > a) & (B.now <= b))
show("was up >= 0.5, half or more given back", (B.run >= .5) & (gb >= .5)); show("was up >= 1, half or more given back", (B.run >= 1) & (gb >= .5)); show("was up >= 0.5, now at a loss", (B.run >= .5) & (B.now < 0)); show("forecast same side", B.sig == 1); show("forecast gone", B.sig == 0); show("forecast reversed", B.sig == -1); show("forecast same side but under half the position", (B.sig == 1) & (B.tg < .5 * B.w))
show("other majors against it by > 0.5 in a day", B.oth < -.5); show("other majors against it by > 1 in a day", B.oth < -1); show("BTC's last bar against it by > 0.3", B.btc < -.3); show("market against (> 0.5) and at a loss", (B.oth < -.5) & (B.now < 0)); show("market against (> 0.5) and still in profit", (B.oth < -.5) & (B.now > 0)); show("market against, small profit 0 .. 0.5", (B.oth < -.5) & (B.now > 0) & (B.now <= .5)); show("market against, loss, forecast not same side", (B.oth < -.5) & (B.now < 0) & (B.sig != 1)); show("market against, loss, forecast same side", (B.oth < -.5) & (B.now < 0) & (B.sig == 1))
