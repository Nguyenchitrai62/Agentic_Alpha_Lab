"""PLAN.md F: crash.npz + the 2017-2019 spot fills -> artifacts/kaggle_crash17/data/crash17.npz"""
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[3]; A = dict(np.load(R / "artifacts/kaggle_crash/data/crash.npz")); B = dict(np.load(R / "artifacts/kaggle_crash17/part17.npz")); na, nb = [str(x) for x in A["names"]], [str(x) for x in B["names"]]; names = na + [x for x in nb if x not in na]
B["coin"] = np.array([names.index(x) for x in nb])[B["coin"]]; assert B["T"].max() < A["T"].min(), "the two parts overlap"; assert (B["exit"] < A["anchors"][0]).all()
O = {k: np.concatenate([A[k], B[k]]) for k in ("q", "tab", "y", "coin", "clock", "rung", "T", "fill", "exit")}; (R / "artifacts/kaggle_crash17/data").mkdir(parents=True, exist_ok=True); np.savez_compressed(R / "artifacts/kaggle_crash17/data/crash17.npz", names=np.array(names), anchors=A["anchors"], **O)
for n, D in (("2020 on", A), ("2017-2019", B)): m = D["coin"] < 5; print(n, "fills", len(D["y"]), "coins", len(np.unique(D["coin"])), "days", len(np.unique(D["T"] // 1440)), "mean result, sigma", round(float(np.clip(D["y"], -6, 6).mean()), 3), "| majors", int(m.sum()), round(float(np.clip(D["y"][m], -6, 6).mean()), 3), "| channel sd", D["q"].astype("float32").std((0, 1)).round(2).tolist())
