"""PLAN.md: books of S1 .. S5 (one seed for all members) and BAG (forecasts averaged over seeds 1-5) through phase_books' own builders -> books_<row>.parquet"""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; s = importlib.util.spec_from_file_location("pb", ROOT / "research/diagnostics/phase_books/phase_books.py"); pb = importlib.util.module_from_spec(s); s.loader.exec_module(pb)
Q = [str(d.date()) for d in pd.date_range("2021-09-24", periods=20, freq=pd.DateOffset(months=3))]; Z = {}
for u in ("nguynchtrai", "trainguyenchi"):
    for f in (ROOT / f"artifacts/kaggle_bag/k_{u}/out").glob("bag_*.npz"): Z.setdefault(f.stem[4:], []).append(dict(np.load(f)))
assert len(Z) == 15 and all(len(v) == 2 for v in Z.values()), {k: len(v) for k, v in Z.items()}
def forecast(n, i, seeds):
    p = [next(z[f"s{q}_{i}"] for z in Z[n] if f"s{q}_{i}" in z) for q in seeds]; return np.mean([np.exp(x) for x in p] if n.split("_")[1].startswith("vol") else p, axis=0)
OLD = pb.OUT; pb.OUT = H; (H / "ckpt").mkdir(exist_ok=True); (H / "ckpt/std_p103_grid.pkl").write_bytes((OLD / "ckpt/std_p103_grid.pkl").read_bytes())
def log(m):
    if "fit " in m or "mismatch" in m: raise SystemExit("a fit was run locally: " + m)
for row, seeds in [(f"S{q}", [q]) for q in range(1, 6)] + [("BAG", [1, 2, 3, 4, 5])]:
    src = pb.Sources(0, native=True); src.tag = "_" + row; m = {}
    for mem in "ABD":
        d = H / "ckpt" / f"s0_native_{row}" / mem; d.mkdir(parents=True, exist_ok=True)
        for k in ("v92", "v94", "v103", "vol92", "vol103"):
            for i, a in enumerate(Q):
                o = pickle.loads((OLD / f"ckpt/s0_native/{mem}/{k}_{a}.pkl").read_bytes()); c = "pvol" if k.startswith("vol") else "pred"; p = forecast(f"{mem}_{k}", i, seeds); assert len(p) == len(o["te"]); o["te"] = o["te"].assign(**{c: p}); (d / f"{k}_{a}.pkl").write_bytes(pickle.dumps(o))
        for sched, n in (("annual", mem), ("quarterly", mem + "q")): m[n] = pb.build_member(mem, sched, src, log)[0]
    b = pb.cb_books(m); b.to_parquet(H / f"books_{row}.parquet"); print(row, b.shape, "mean gross", round(float(b.abs().sum(axis=1).mean()), 3), flush=True)
