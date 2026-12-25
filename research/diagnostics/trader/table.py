"""PLAN.md: every row against K12S, paired draws. table.py dev|last [row to compare with]"""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[3]; s = importlib.util.spec_from_file_location("rm", R / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm); st = sys.argv[1]; ys = range(4) if st == "dev" else [4]
runs = {k: {n: v["run"] for n, v in x.items()} for k, x in pickle.loads((Path(__file__).parent / ("runs.pkl" if st == "dev" else "runs_last.pkl")).read_bytes()).items()}
def m(k): y = [rm.year_reset(runs, k, i) for i in ys]; r = [q["R"] for q in y]; return [100 * (np.prod([1 + v / 100 for v in r]) ** (1 / len(r)) - 1), min(r), max(q["DD"] for q in y)] + r
ref = sys.argv[2] if len(sys.argv) > 2 else "SEQ"; rows = sorted({n.split("#")[0] for n in runs[0] if all(f"{n.split('#')[0]}#4" in runs[k] for k in range(4))}); x = np.array([m(f"{ref}#{d}") for d in range(5)]); print("against", ref, x.mean(0).round(2).tolist())
for b in rows:
    if "_" not in b: continue
    y = np.array([m(f"{b}#{d}") for d in range(5)]); d = y - x; print(f"{b:8s} {y.mean(0).round(2).tolist()} | gain {d[:, 0].mean():+.3f} t {d[:, 0].mean() / max(d[:, 0].std(ddof=1), 1e-9) * 5 ** .5:+.1f} by year {d[:, 3:].mean(0).round(2).tolist()} worst {d[:, 1].mean():+.2f} DD {d[:, 2].mean():+.2f}")
