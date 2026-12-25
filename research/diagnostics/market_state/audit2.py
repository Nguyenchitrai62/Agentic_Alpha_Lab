"""PLAN.md, checks 2 (states late, side of now) and 4 (groups of inputs missing), selection years, bar by bar."""
from pathlib import Path
import numpy as np, pandas as pd
P_ = Path(__file__).resolve().parent; src = (P_ / "state.py").read_text(encoding="utf-8").replace("Path(__file__).resolve()", f"Path(r'{P_ / 'state.py'}')"); src = src[:src.index('for kind in ("GB", "GB2", "RR"):')]; exec(compile(src, "state", "exec")); del M; gc.collect()
nM, nD = len(mc), len(DIRL); names_ = mc + ["f_now", "f_7"] + [f"own{i}" for i in range(7)] + ["hs", "hc"] + [mc[i] + "*s" for i in DIRL] + ["f_now*s", "f_7*s"] + [f"own{i}*s" for i in range(6)] + ["side"]; assert len(names_) == XA.shape[1]; base = lambda c: c.replace("*s", "")
grp = {"options": ("dvol", "dvol1", "dvol7", "dvolrv"), "funding": ("fund", "fund7", "fundbtc7", "fundneg", "f_now", "f_7"), "open interest": ("oib1", "oib7", "oi1", "oi7"), "positioning": ("top", "ret", "tak"), "premiums": ("pre4", "pre24", "cb", "cb7", "bfx7"), "breadth": ("up1", "up7", "up28", "disp", "common"), "BTC trend": ("btc1", "btc7", "btc28", "btc90", "btc200", "btcvol"), "own returns 1-28 d": ("own0", "own1", "own2", "own3"), "majors' last bar / day": ("own4", "own5"), "own volatility": ("own6",), "hour": ("hs", "hc"), "side": ("side",)}; col = {g: [i for i, n in enumerate(names_) if base(n) in v] for g, v in grp.items()}; assert sum(map(len, col.values())) == len(names_)
pr = np.full(n, -1); pr[1:] = np.where(key[1:] == key[:-1], np.arange(n - 1), -1); V = {}
def late(rows, k):
    q = rows.copy()
    for _ in range(k): q = np.where(q >= 0, pr[np.maximum(q, 0)], -1)
    return np.where(q >= 0, q, rows)
for a in range(4):
    tr = TA + 1440 < A[a] - 10080; te_ = np.flatnonzero(real & (yrA == a)); w = np.where(real[tr], 4., 1.)
    for sd_ in (0, 1):
        m = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=300, min_samples_leaf=1000, l2_regularization=5., random_state=sd_).fit(XA[tr], yA[tr], w); g = m.predict(XA[tr]); mu, sg = g.mean(), max(g.std(), 1e-6); Q = {"model": XA[te_]}
        for k in (1, 6, 18): z = late(ix[te_], k); Q[f"states {4 * k} h late, side of now"] = state(T[z], coin[z], own[z], sA[te_])
        for nme, c_ in col.items(): x = XA[te_].copy(); x[:, c_] = np.nan; Q["without " + nme] = x
        for nme, x in Q.items(): V.setdefault((nme, sd_), []).append((ix[te_], np.clip(1 + .5 * (m.predict(x) - mu) / sg, 0, 1.5)))
    print("anchor", a, flush=True)
j = np.flatnonzero(mj & hv & (T >= A[0]) & (T < A[4])); yr = np.searchsorted(A, T[j], side="right") - 1; ky = key[j]; W0, rt = rl[j], np.nan_to_num(Z["ret"][j]); fst = np.r_[True, ky[1:] != ky[:-1]]
def pnl(sh): w = W0 * sh; w0 = np.r_[0., w[:-1]]; w0[fst] = 0.; return np.bincount(yr, 100 * (w * rt - 4e-4 * np.abs(w - w0)) / 4, 4)
for (nme, sd_), v in sorted(V.items(), key=lambda x: (x[0][1], list(dict.fromkeys(q[0] for q in V)).index(x[0][0]))):
    s_ = np.ones(n); [s_.__setitem__(i, p) for i, p in v]; s_ = s_[j]; mean_ = (np.bincount(yr, s_) / np.bincount(yr))[yr]; d = pnl(s_) - pnl(mean_); print(f"training {sd_ + 1} {nme:36s} gain over its constant {d.round(1)} sum {d.sum():6.1f}")
