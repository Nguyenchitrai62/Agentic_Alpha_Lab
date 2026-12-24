"""PLAN.md: FLOW forecasts at the close of each 4h bar -> book with the members' rule -> FLOW.parquet; rank correlation, selection years only."""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; s = importlib.util.spec_from_file_location("v144f", ROOT / "research/parallel/rounds/parallel-20260906-r2/v144/v144_deploy_v3.py"); v = importlib.util.module_from_spec(s); s.loader.exec_module(v)
P = pd.read_parquet(ROOT / "research/diagnostics/onemodel/panel.parquet", columns=["t", "sym", "open", "vol42", "rib", "y42"]); S = ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]; r = []
for k in range(5):
    z = np.load(ROOT / f"artifacts/kaggle_flow/out/pred_{k}.npz")
    for c in S: u = z[f"{c}_t"] + 1; m = u % 16 == 0; r.append(pd.DataFrame({"t": pd.to_datetime(u[m] * 900 - 14400, unit="s", utc=True), "sym": c, "pred": z[f"{c}_p"][m][:, 1:].mean(1)}))
d = pd.concat(r).drop_duplicates(["t", "sym"])
for x in (P, d): x["t"] = x["t"].astype("datetime64[ns, UTC]")
d = d.merge(P, on=["t", "sym"]); d = d[np.isfinite(d.pred) & np.isfinite(d.vol42)]
print("rows", len(d), "sd", round(float(d.pred.std()), 3), "| rank correlation with the 7-day move", {y: round(float(g[["pred", "y42"]].corr(method="spearman").iloc[0, 1]), 3) for y in range(2021, 2025) for g in [d[(d.t >= f"{y}-09-24") & (d.t < f"{y + 1}-09-24")]]})
W = v.v125.phased(v.v125.raw_ls(d), list(range(6))); W.mul(v.v115.v114.v113.v94.vol_target_scale(P, W), axis=0)[S].to_parquet(H / "FLOW.parquet")
