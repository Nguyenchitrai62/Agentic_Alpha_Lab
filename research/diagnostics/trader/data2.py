"""PLAN.md, generation 2: bars.npz + the teacher signal known at every open -> artifacts/kaggle_trader2/data/bars.npz"""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; z = dict(np.load(R / "artifacts/kaggle_trader/data/bars.npz")); t = pd.read_parquet(R / "artifacts/trader_teacher.parquet"); t["T"] = pd.to_datetime(t.t, utc=True).astype("datetime64[ns, UTC]").astype("int64") // 60_000_000_000 + 240; te = np.full(len(z["T"]), np.nan, "float32")
for si, s in enumerate(z["names"]):
    g = t[t.sym == s].sort_values("T"); j = np.flatnonzero(z["coin"] == si)
    if not len(g) or not len(j): continue
    k = np.searchsorted(g["T"].to_numpy(), z["T"][j], side="right") - 1; ok = (k >= 0) & (z["T"][j] - g["T"].to_numpy()[np.maximum(k, 0)] < 480); te[j[ok]] = g.signal.to_numpy()[k[ok]]
z["teach"] = te; (R / "artifacts/kaggle_trader2/data").mkdir(parents=True, exist_ok=True); np.savez_compressed(R / "artifacts/kaggle_trader2/data/bars.npz", **z)
A = z["anchors"]; r = np.clip(z["ret"] / z["sig"], -8, 8); ok = np.isfinite(te) & np.isfinite(r); print("bars with a teacher", int(ok.sum()), "coins", len(np.unique(z["coin"][ok])))
for n, a, b in [("before the first anchor", 0, A[0])] + [(str(2021 + i), A[i], A[i + 1]) for i in range(4)]:
    q = ok & (z["T"] >= a) & (z["T"] < b); x = te[q] * r[q]; m = z["coin"][q] < 5; d = pd.Series(x).groupby(z["T"][q] // 1440).mean(); print(f"{n:24s} signal x next return, sigma per bar: all coins {x.mean():+.4f}, majors {x[m].mean():+.4f} | t over days {d.mean() / d.std() * len(d) ** .5:+.1f}")
