"""PLAN.md: JOINT in place of the crash network, paired draws. table_joint.py dev|last"""
import importlib.util, pickle, sys
import numpy as np
s = importlib.util.spec_from_file_location("rm", "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm); st = sys.argv[1]; ys = range(4) if st == "dev" else [4]
R = {k: {n: v["run"] for n, v in x.items()} for k, x in pickle.loads(open(f"research/diagnostics/frames/{'runs' if st == 'dev' else 'runs_last'}.pkl", "rb").read()).items()}
def m(k): y = [rm.year_reset(R, k, i) for i in ys]; r = [q["R"] for q in y]; return [100 * (np.prod([1 + v / 100 for v in r]) ** (1 / len(r)) - 1), min(r), max(q["DD"] for q in y)] + r
z = {n: np.array([m(f"{n}#{d}") for d in range(5)]) for n in ("SEQ", "SEQ2", "J1", "J2", "Q1", "Q2") if all(f"{n}#4" in R[k] for k in range(4))}
for n, v in z.items(): print(n, "mean, worst, DD, years", v.mean(0).round(2).tolist())
p = lambda a, b: (z[a] + z[b]) / 2
for n, d in (("J - in use", p("J1", "J2") - p("SEQ", "SEQ2")), ("J - Q", p("J1", "J2") - p("Q1", "Q2"))): print(n, d.mean(0).round(2).tolist(), "t", round(d[:, 0].mean() / d[:, 0].std(ddof=1) * 5 ** .5, 1))
