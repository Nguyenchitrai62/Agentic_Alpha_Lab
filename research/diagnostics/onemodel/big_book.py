"""PLAN.md: forecasts of the all-coin transformer -> book with the members' own long / short rule, vol sizing and vol target -> BIG.parquet"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; s = importlib.util.spec_from_file_location("v144b", ROOT / "research/parallel/rounds/parallel-20260906-r2/v144/v144_deploy_v3.py"); v = importlib.util.module_from_spec(s); s.loader.exec_module(v)
P = pd.read_parquet(H / "panel.parquet", columns=["t", "sym", "open", "vol42", "rib"]); S = ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]; r = []
for k in range(5):
    z = np.load(ROOT / f"artifacts/kaggle_big/out/pred_{k}.npz")
    for c in S: r.append(pd.DataFrame({"t": pd.to_datetime(z[f"{c}_t"] * 14400, unit="s", utc=True), "sym": c, "pred": z[f"{c}_p"][:, 1:].mean(1)}))
d = pd.concat(r).drop_duplicates(["t", "sym"]); P["t"] = P["t"].astype("datetime64[ns, UTC]"); d["t"] = d["t"].astype("datetime64[ns, UTC]"); d = d.merge(P, on=["t", "sym"]).dropna(); print("rows", len(d), d.t.min(), d.t.max(), "sd of the forecast", round(float(d.pred.std()), 3))
W = v.v125.phased(v.v125.raw_ls(d), list(range(6))); W.mul(v.v115.v114.v113.v94.vol_target_scale(P, W), axis=0)[S].to_parquet(H / "BIG.parquet")
