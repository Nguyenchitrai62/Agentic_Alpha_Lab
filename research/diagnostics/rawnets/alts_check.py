"""PLAN.md, other coins: does the size factor of the crash network pay on the 72 coins it is not used for? Written before the forecasts existed."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; C = {k: v for k, v in np.load(R / "artifacts/kaggle_crash/data/crash.npz").items() if k != "q"}; A = C["anchors"]; F = pd.DataFrame({k: C[k] for k in ("T", "coin", "clock", "rung", "fill")}).assign(y=np.clip(C["y"], -6, 6)); P = []
for a in range(5): z = np.load(R / f"artifacts/kaggle_crash/alts/out/crash_{a}.npz"); lo, hi = z["seq_cut"]; P.append(pd.DataFrame({k: z[k] for k in ("T", "coin", "clock", "rung")}).assign(p=z["seq"], w=np.where(z["seq"] >= hi, 1.5, np.where(z["seq"] <= lo, .5, 1.)), yr=a))
F = F.merge(pd.concat(P), on=["T", "coin", "clock", "rung"], validate="1:1"); F["day"] = F.fill // 1440
def show(n, g):
    o, tot = [], []
    for a, q in g.groupby("yr"):
        m = q.w / q.w.mean() * q.y - q.y; tot.append(pd.DataFrame({"d": q.day, "m": m})); rk = q.p.rank(pct=True); o.append((2021 + a, len(q), round(float(q.p.corr(q.y, method="spearman")), 3), f"{m.mean():+.3f}", round(float(q.y[q.w == .5].mean()), 2), round(float(q.y[q.w == 1].mean()), 2), round(float(q.y[q.w == 1.5].mean()), 2)))
    t = pd.concat(tot); e = (t.m - 0).groupby(t.d).sum(); print(f"{n}: sizing gain {t.m.mean():+.4f} sigma a fill, t {e.sum() / np.sqrt((e ** 2).sum()):+.1f}, plain mean {g.y.mean():+.3f}"); [print("   ", x) for x in [("year", "fills", "rank corr", "gain", "mean x0.5", "x1", "x1.5"), *o]]
show("72 other coins", F[F.coin >= 5]); show("the five majors, for comparison", F[F.coin < 5])
c = F[F.coin >= 5].groupby("coin").apply(lambda q: (q.w / q.w.mean() * q.y - q.y).mean()); print("coins with a gain:", f"{(c > 0).mean():.0%} of {len(c)}")
