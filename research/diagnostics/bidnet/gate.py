"""PLAN.md, BIDNET: the gate on single fills, selection years only; a fill is taken with the best of its three targets"""
import sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[3]; n = "bid"; D = np.load(R / f"artifacts/kaggle_{n}/data/fills.npz"); y, T, rung, coin = np.clip(D["y"], -6, 6), D["T"], D["rung"], D["coin"]; bar = None; B = D["bar"] if bar else None
for g in ("p0", "p1", "both"):
    ok, rows, allr, alld = True, [], [], []
    for a in range(4):
        z = np.load(R / f"artifacts/kaggle_{n}/out/pred_{a}.npz"); i = z["row"]; p = (z["p0"] + z["p1"]) / 2 if g == "both" else z[g]; m = B[i] == bar if bar else np.ones(len(i), bool); i, p = i[m], p[m]; best = p.argmax(1); v = y[i][np.arange(len(i)), best]; c = p.max(1) > .10; r = v[c]; rest = v[~c].mean(); rows.append((int(c.sum()), round(float(r.mean()), 3) if len(r) else None, round(float(rest), 3), len(np.unique(T[i][c] // 1440)))); ok &= len(r) >= 100 and r.mean() > 0 and r.mean() > rest; allr.append(r); alld.append(T[i][c] // 1440)
    weak = np.concatenate(allr[:2]).mean(); ok &= weak >= .10; r, d = np.concatenate(allr), np.concatenate(alld); u, inv = np.unique(d, return_inverse=True); e = np.bincount(inv, r - r.mean()); t = r.mean() / (np.sqrt((e ** 2).sum()) / len(r)); print(n, bar or '', {"p0": "training 1", "p1": "training 2", "both": "both averaged"}[g], "| by year (chosen, their mean, mean of the rest, days)", rows, f"| all {len(r)} mean {r.mean():.3f} sigma, t {t:.1f} over {len(u)} days, 2021 and 2022 together {weak:+.3f} |", "PASS" if ok and t >= 3 else "fail")
