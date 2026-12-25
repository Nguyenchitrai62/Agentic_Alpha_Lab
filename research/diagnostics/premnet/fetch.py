"""PLAN.md: 1m premium index of the training alts for the months in which they have dip fills (data.binance.vision, two connections at most, slow) -> data/raw/premium_1m_alts_20261225/<SYM>.parquet. Run with python -I -X utf8."""
import io, time, zipfile
from pathlib import Path
import numpy as np, pandas as pd, requests
R = Path(__file__).resolve().parents[3]; O = R / "data/raw/premium_1m_alts_20261225"; O.mkdir(parents=True, exist_ok=True); D = np.load(R / "artifacts/kaggle_crash/data/crash.npz"); names, coin, E = [str(x) for x in D["names"]], D["coin"], D["fill"]; S = requests.Session(); T0 = time.time(); need = {}
for c, s in enumerate(names):
    if c >= 5: need[s] = sorted({str(p) for q in (0, 240) for p in np.unique(((E[coin == c] - q) * 60).astype("datetime64[s]").astype("datetime64[M]"))})
print("files", sum(map(len, need.values())), flush=True)
for s, mo in need.items():
    p = O / f"{s}.parquet"
    if p.exists(): continue
    rows, none = [], 0
    for m in mo:
        for k in range(5):
            try: r = S.get(f"https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/{s}/1m/{s}-1m-{m}.zip", timeout=60)
            except requests.RequestException: time.sleep(5 * (k + 1)); continue
            if r.status_code in (200, 404): break
            time.sleep(10 * (k + 1))
        else: raise SystemExit(f"{s} {m} failed")
        time.sleep(.1)
        if r.status_code == 404: none += 1; continue
        z = zipfile.ZipFile(io.BytesIO(r.content)); d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4], names=["t", "c"], dtype=str); d = d[d.t != "open_time"]; rows.append(pd.DataFrame({"t": d.t.astype("int64") // 60000, "c": d.c.astype("float32")}))
    d = pd.concat(rows).drop_duplicates("t").sort_values("t") if rows else pd.DataFrame({"t": [], "c": []}); d.to_parquet(p, index=False); print(s, "months", len(mo), "not published", none, "minutes", len(d), f"{time.time() - T0:.0f}s", flush=True)
