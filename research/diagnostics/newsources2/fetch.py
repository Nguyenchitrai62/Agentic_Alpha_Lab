"""fetch.py vaults | bybit | fund : public data for PLAN.md"""
import sys, time, json, pandas as pd, requests
from pathlib import Path
R = Path(__file__).resolve().parents[3]; A = R / "data/raw/newsources_20261224"; O = R / "data/raw/newsources2_20261224"; S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; research-script)"
def call(f, n=6):
    for i in range(n):
        try:
            r = f()
            if r.status_code == 200: return r.json()
            print(r.status_code, flush=True); time.sleep(30 if r.status_code in (418, 429) else 5)
        except Exception as e: print(type(e).__name__, flush=True); time.sleep(5)
def vaults():
    v = json.load(open(A / "hl_vaults.json")); w = [x["summary"] for x in v if max([abs(float(y)) for y in dict(x["pnls"]).get("allTime", [])], default=0) > 1e4]; out = []; print(len(w), flush=True)
    for i, s in enumerate(w):
        j = call(lambda: S.post("https://api.hyperliquid.xyz/info", json={"type": "vaultDetails", "vaultAddress": s["vaultAddress"]}, timeout=60)); time.sleep(1.1)
        if not j: continue
        p = dict(j["portfolio"])["allTime"]; q = dict(p["pnlHistory"]); out += [(s["vaultAddress"], s["name"], s["isClosed"], s["createTimeMillis"], t, float(a), float(q.get(t, "nan"))) for t, a in p["accountValueHistory"]]
        if i % 100 == 0: print(i, len(out), flush=True)
    pd.DataFrame(out, columns="addr name closed created t equity pnl".split()).to_parquet(O / "vaults.parquet"); print("done", len(out))
def bybit():
    import numpy as np; D = R / "data/raw/um_all_20261224"; z = {}
    for p in D.glob("*USDT_4h.parquet"): d = pd.read_parquet(p, columns=["open_time", "quote_volume"]); d["quote_volume"] = d.quote_volume.astype(float); z[p.name[:-11]] = d[d.open_time >= "2021-06-01"].groupby(d.open_time.dt.year).quote_volume.median()
    t = pd.DataFrame(z).T; u = sorted(set().union(*[t[c].nlargest(40).index for c in t.columns])); print(len(u), flush=True); out = []
    for s in u:
        e = int(time.time() * 1000)
        while e > 1622505600000:
            j = call(lambda: S.get("https://api.bybit.com/v5/market/funding/history", params=dict(category="linear", symbol=s, limit=200, endTime=e), timeout=60)); l = ((j or {}).get("result") or {}).get("list") or []; time.sleep(.12)
            if not l: break
            out += [(s, int(x["fundingRateTimestamp"]), float(x["fundingRate"])) for x in l]; e = int(l[-1]["fundingRateTimestamp"]) - 1
            if len(l) < 200: break
    d = pd.DataFrame(out, columns=["s", "t", "rate"]).drop_duplicates(["s", "t"]); d["t"] = pd.to_datetime(d.t, unit="ms", utc=True); d.to_parquet(O / "bybit_funding.parquet"); print("done", d.s.nunique(), len(d))
def fund():
    out = []
    for s in ("XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT"):
        a = 1764547200000
        while True:
            j = call(lambda: S.get("https://fapi.binance.com/fapi/v1/fundingRate", params=dict(symbol=s, startTime=a, limit=1000), timeout=60)) or []; time.sleep(1.5); out += [(s, x["fundingTime"], float(x["fundingRate"])) for x in j]
            if len(j) < 1000: break
            a = j[-1]["fundingTime"] + 1
    d = pd.DataFrame(out, columns=["s", "t", "rate"]); d["t"] = pd.to_datetime(d.t, unit="ms", utc=True); d.to_parquet(O / "gold_funding.parquet"); print(d.groupby("s").t.agg(["min", "max", "size"]))
{"vaults": vaults, "bybit": bybit, "fund": fund}[sys.argv[1]]()
