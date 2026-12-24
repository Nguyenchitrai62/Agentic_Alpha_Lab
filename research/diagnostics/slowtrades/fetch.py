"""Public data for PLAN.md: UVXY / VIX / VIX3M daily bars and the DefiLlama unlock schedules."""
import sys, time, json, pandas as pd, requests
from pathlib import Path
O = Path(__file__).resolve().parents[3] / "data/raw/slowtrades_20261224"; S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; research-script)"
if sys.argv[1] == "vix":
    out = []
    for s in ("UVXY", "^VIX", "^VIX3M"):
        r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", params=dict(period1=1230768000, period2=int(time.time()), interval="1d"), timeout=60); j = r.json()["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}); d["date"] = pd.to_datetime(j["timestamp"], unit="s", utc=True); d["s"] = s; out.append(d); time.sleep(2)
    d = pd.concat(out); d.to_parquet(O / "vix.parquet"); print(d.groupby("s").date.agg(["min", "max", "size"]))
else:
    B = "https://defillama-datasets.llama.fi/"; l = S.get(B + "emissionsProtocolsList", timeout=60).json(); print(len(l), flush=True); D = {}
    for i, n in enumerate(l):
        try: r = S.get(B + f"emissions/{n}", timeout=60); D[n] = r.json() if r.status_code == 200 else None
        except Exception as e: print(n, type(e).__name__, flush=True)
        time.sleep(.3)
    json.dump(D, open(O / "unlocks.json", "w")); print("ok", sum(v is not None for v in D.values()))
