"""Seed 0 against the stored fits. check0.py local | <folder with bag_*.npz>"""
import pickle, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; R = H.parents[2]; sys.path.insert(0, str(H)); import bag
Q = [str(np.datetime64("2021-09-24") if i == 0 else f"{2021 + (8 + 3 * i) // 12}-{(8 + 3 * i) % 12 + 1:02d}-24") for i in range(20)]; w = 0.
for f in sorted((R / "artifacts/kaggle_bag/data").glob("*.npz")) if sys.argv[1] != "local" else [R / f"artifacts/kaggle_bag/data/{n}.npz" for n in ("D_v92", "A_v103", "B_vol92")]:
    m, k = f.stem.split("_")
    for i in ((0, 9, 18) if sys.argv[1] != "local" else (0,)):
        o = pickle.loads((R / f"research/diagnostics/phase_books/ckpt/s0_native/{m}/{k}_{Q[i]}.pkl").read_bytes())["te"]; ref = o["pvol" if k.startswith("vol") else "pred"].to_numpy(float)
        if sys.argv[1] == "local": D = dict(np.load(f)); te, p = bag.fits(D, bag.ANCH[i], 0)
        else: Z = np.load(Path(sys.argv[1]) / f"bag_{f.stem}.npz"); te, p = Z[f"te{i}"], Z[f"s0_{i}"]
        p = np.exp(p) if k.startswith("vol") else p; assert len(p) == len(ref), (f.stem, i, len(p), len(ref)); d = float(np.abs(p - ref).max()); w = max(w, d); print(f.stem, Q[i], len(ref), "largest difference", f"{d:.2e}", "correlation", round(float(np.corrcoef(p, ref)[0, 1]), 5))
print("worst", w)
