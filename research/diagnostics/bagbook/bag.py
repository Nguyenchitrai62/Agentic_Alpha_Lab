"""PLAN.md: the fits of the six members with other seeds. Public market data only. SEEDS is set per job; seed 0 is a check on three anchors."""
import glob, os, time, numpy as np, sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
SEEDS = [1, 2, 3]; T0 = time.time(); F = sorted(glob.glob("/kaggle/input/**/[ABD]_*.npz", recursive=True)); print("sklearn", sklearn.__version__, "numpy", np.__version__, "cpus", os.cpu_count(), "files", len(F), flush=True)
ANCH = [int(np.datetime64(f"{2021 + (8 + 3 * i) // 12}-{(8 + 3 * i) % 12 + 1:02d}-24T00", "h").astype(int)) // 4 for i in range(20)]
def fits(D, a, seed):
    x, y, t = D["x"], D["y"], D["t"]; cut = a - int(D["emb"]); te = np.flatnonzero((t >= a) & (t < a + 365 * 6)); p = np.zeros((len(te), y.shape[1]))
    for k, g in enumerate(D["gap"]): tr = np.flatnonzero((t < cut) & np.isfinite(y[:, k]) & (t + int(g) < cut)); p[:, k] = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=400, min_samples_leaf=300, l2_regularization=1., random_state=seed).fit(x[tr], y[tr, k]).predict(x[te])
    return te, p.mean(1)
if __name__ == "__main__":
    done = {}
    for f in F:
        D = dict(np.load(f)); n = os.path.basename(f)[:-4]; key = (n.split("_")[1], D["x"].shape, float(np.nansum(D["x"][::997]))); out = {}
        if n.split("_")[1].startswith("vol") and key in done: out = done[key]; print(n, "same inputs as an earlier member", flush=True)
        else:
            for sd in [0] + SEEDS:
                for i, a in enumerate(ANCH):
                    if sd == 0 and i not in (0, 9, 18): continue
                    te, p = fits(D, a, sd); out[f"te{i}"] = te; out[f"s{sd}_{i}"] = p
                print(n, "seed", sd, f"{time.time() - T0:.0f}s", flush=True)
            done[key] = out
        np.savez_compressed(f"bag_{n}.npz", **out)
    print("DONE", f"{time.time() - T0:.0f}s")
