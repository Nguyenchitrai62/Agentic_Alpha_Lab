"""PLAN.md: table.py dev|last"""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; s = importlib.util.spec_from_file_location("rm", R / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm); st = sys.argv[1]; ys = range(4) if st == "dev" else [4]; U = lambda t: pd.Timestamp(t, tz="UTC")
runs = {k: {n: v["run"] for n, v in x.items()} for k, x in pickle.loads((Path(__file__).parent / ("runs.pkl" if st == "dev" else "runs_last.pkl")).read_bytes()).items()}
def m(k):
    y = [rm.year_reset(runs, k, i) for i in ys]; r = [q["R"] for q in y]; z = [rm.v388.hourly(runs[q][k], U("2021-09-24 04:00"), U("2025-09-24") if st == "dev" else rm.v388.Y1) for q in range(4)]; e, l = sum(x[0] for x in z) / 4, sum(x[1] for x in z) / 4; return [100 * (np.prod([1 + v / 100 for v in r]) ** (1 / len(r)) - 1), max(q["DD"] for q in y), 100 * float((1 - l / e.cummax()).max())] + r
for n in ("SEQ", "SA", "SB", "SC"):
    if all(f"{n}#4" in runs[k] for k in range(4)): v = np.array([m(f"{n}#{d}") for d in range(5)]).mean(0); print(f"{n:4s} %/month {v[0]:.2f} yearly DD {v[1]:.1f} full DD {v[2]:.1f} years {v[3:].round(2).tolist()} | return per DD {v[0] / v[1]:.3f}")
