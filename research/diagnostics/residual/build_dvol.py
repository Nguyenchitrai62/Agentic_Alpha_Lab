"""PLAN.md: crash.npz with DVOL as two more summary values -> artifacts/kaggle_dvol/data/dvol.npz"""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; D = dict(np.load(R / "artifacts/kaggle_crash/data/crash.npz")); d = pd.read_parquet(R / "data/raw/dvol_20260924/dvol_hourly.parquet").sort_values("avail_utc"); a = pd.DatetimeIndex(pd.to_datetime(d.avail_utc, utc=True)).as_unit("s").asi8 // 60; v = d.dvol_close.to_numpy(float)
i = np.searchsorted(a, D["fill"], side="right") - 1; ok = (i >= 0) & (D["fill"] - a[np.maximum(i, 0)] <= 180) & np.isfinite(v[np.maximum(i, 0)]); x = np.where(ok, np.log(np.where(ok, v[np.maximum(i, 0)], 70.) / 70), 0.)
D["tab"] = np.concatenate([D["tab"], np.stack([x, ok], 1).astype("float32")], 1); O = R / "artifacts/kaggle_dvol/data"; O.mkdir(parents=True, exist_ok=True); np.savez_compressed(O / "dvol.npz", **D); y = pd.to_datetime(D["fill"] * 60, unit="s").year; print(D["tab"].shape, "share with DVOL by year", {int(k): round(float(ok[y == k].mean()), 3) for k in np.unique(y)}, "latest availability used minus fill, minutes", int((a[i[ok]] - D["fill"][ok]).max()))
