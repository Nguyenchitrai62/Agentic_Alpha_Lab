"""PLAN.md, smoothed comparison: every row over 12 common weight-noise draws."""
import importlib.util, json, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; RD = H.parents[2] / "research/parallel/rounds/parallel-20260906-r2"
s = importlib.util.spec_from_file_location("v310", RD / "v310/v310_manual_book_robust_evolution.py"); v = importlib.util.module_from_spec(s); s.loader.exec_module(v); v.init_worker(); W0 = v.W; G = W0["grp"]; base = (2 * G["wA"] + 2 * G["wB"] + G["wD"]) / 5
def run(mix, n): G["wP"] = 6 * mix - (2 * G["wA"] + 2 * G["wB"] + G["wD"]); r = v.run_genome(v.encode(dict(target=.25, cap=2., wP=1))); m = v.metrics(r, [0, 1, 2, 3]); y = [v.metrics(r, [k])["R"] for k in range(4)]; print(n, m["R"], "worst", m["W"], "DD", m["DD"], "F", round(v.fitness(r, [0, 1, 2, 3]), 4), y, flush=True); return m["R"], m["W"]
b = {k: pd.read_parquet(H / f"book_{k}.parquet").reindex(W0["idx"]).ffill().fillna(0.)[W0["cols"]].to_numpy(float) for k in ("POOL5", "P9305")}; R = {"base": base, "POOL5 10%": .9 * base + .1 * b["POOL5"], "POOL5 20%": .8 * base + .2 * b["POOL5"], "POOL5 30%": .7 * base + .3 * b["POOL5"], "P9305 20%": .8 * base + .2 * b["P9305"]}; o = {k: [] for k in R}
import contextlib, io
for i in range(12):
    e = 1 + np.random.default_rng(100 + i).normal(0, .05, base.shape)
    for k, x in R.items():
        with contextlib.redirect_stdout(io.StringIO()): o[k].append(run(x * e, k))
    print(i, {k: v[-1][0] for k, v in o.items()}, flush=True)
z = {k: np.array(v) for k, v in o.items()}
for k in R: d = z[k] - z["base"]; print(f"{k:10s} mean {z[k][:, 0].mean():.3f} worst {z[k][:, 1].mean():.3f}", "" if k == "base" else f"| gain {d[:, 0].mean():+.3f} t {d[:, 0].mean() / d[:, 0].std(ddof=1) * 12 ** .5:+.1f} | worst-year gain {d[:, 1].mean():+.3f} | better in {(d[:, 0] > 0).sum()} of 12")
