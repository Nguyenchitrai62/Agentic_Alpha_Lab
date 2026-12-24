"""Is the pooled member worth having at all? Base books alone, and base with tiny random disturbances of the weights (noise floor of the MANUAL engine). Descriptive."""
import importlib.util, json, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; RD = H.parents[2] / "research/parallel/rounds/parallel-20260906-r2"
s = importlib.util.spec_from_file_location("v310", RD / "v310/v310_manual_book_robust_evolution.py"); v = importlib.util.module_from_spec(s); s.loader.exec_module(v); v.init_worker(); W0 = v.W; G = W0["grp"]; base = (2 * G["wA"] + 2 * G["wB"] + G["wD"]) / 5
def run(mix, n): G["wP"] = 6 * mix - (2 * G["wA"] + 2 * G["wB"] + G["wD"]); r = v.run_genome(v.encode(dict(target=.25, cap=2., wP=1))); m = v.metrics(r, [0, 1, 2, 3]); y = [v.metrics(r, [k])["R"] for k in range(4)]; print(n, m["R"], "worst", m["W"], "DD", m["DD"], "F", round(v.fitness(r, [0, 1, 2, 3]), 4), y, flush=True); return m["R"], m["W"]
run(base, "base alone      "); m = pd.read_parquet(H / "book_POOL5.parquet").reindex(W0["idx"]).ffill().fillna(0.)[W0["cols"]].to_numpy(float); run(.8 * base + .2 * m, "base + 20% POOL5"); run(.9 * base + .1 * m, "base + 10% POOL5"); o = []
for i in range(8): e = np.random.default_rng(i).normal(0, .05, base.shape); o.append(run(base * (1 + e), f"base, weights +-5 % noise #{i}"))
o = np.array(o); print("noise floor: mean", o.mean(0).round(3), "sd", o.std(0, ddof=1).round(3))
