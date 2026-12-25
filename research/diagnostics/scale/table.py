"""PLAN.md: table.py dev|last"""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[2]; s = importlib.util.spec_from_file_location("rm", R / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm); st = sys.argv[1]; U = lambda t: pd.Timestamp(t, tz="UTC")
runs = {k: {n: v["run"] for n, v in x.items()} for k, x in pickle.loads((H / ("runs.pkl" if st == "dev" else "runs_last.pkl")).read_bytes()).items()}; ys = range(4) if st == "dev" else [4]
def m(k):
    y = [rm.year_reset(runs, k, i) for i in ys]; r = [q["R"] for q in y]; z = [rm.v388.hourly(runs[q][k], U("2021-09-24 04:00"), U("2025-09-24") if st == "dev" else rm.v388.Y1) for q in range(4)]; e, l = sum(x[0] for x in z) / 4, sum(x[1] for x in z) / 4; return [100 * (np.prod([1 + v / 100 for v in r]) ** (1 / len(r)) - 1), min(r), max(q["DD"] for q in y), 100 * float((1 - l / e.cummax()).max())] + r
for n, ab in (("x1.00", ("SEQ", "SEQ2")), ("x1.15", ("X115a", "X115b")), ("x1.30", ("X130a", "X130b")), ("x1.45", ("X145a", "X145b"))):
    z = np.array([[m(f"{q}#{d}") for d in range(5)] for q in ab]); a = z.mean((0, 1)); print(n, f"mean {a[0]:.2f} worst {a[1]:.2f} yearly DD {a[2]:.1f} full DD {a[3]:.1f} years {a[4:].round(2).tolist()} | per training: mean {z[..., 0].mean(1).round(2).tolist()} full DD {z[..., 3].mean(1).round(1).tolist()}")
