"""All USDT perps (delisted included): monthly 4h klines + funding from data.binance.vision -> data/raw/um_all_20261224/{SYM}_4h.parquet, _funding.parquet"""
import io, re, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd, requests
ROOT = Path(__file__).resolve().parents[3]; OUT = ROOT / "data/raw/um_all_20261224"; OUT.mkdir(parents=True, exist_ok=True)
S3, WEB = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision", "https://data.binance.vision/"
S = requests.Session(); S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=40, max_retries=3))

def get(u, **k):
    for i in range(6):
        try:
            r = S.get(u, timeout=30, **k)
            if r.status_code == 200: return r
            if r.status_code == 404: return None
        except requests.RequestException: pass
        time.sleep(1 + 2 * i)
    raise RuntimeError(u)

def ls(prefix, tag):
    out, m = [], ""
    while True:
        t = get(S3, params=dict(delimiter="/", prefix=prefix, marker=m)).text
        x = re.findall(rf"<{tag}>([^<]*)</{tag}>", t); x = [q for q in x if q != prefix]; out += x
        if "<IsTruncated>true" not in t or not x: return out
        m = re.search(r"<NextMarker>([^<]*)<", t); m = m.group(1) if m else x[-1]

C = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades", "taker_base", "taker_quote", "ignore"]
def one(sym):
    done = OUT / f"{sym}_4h.parquet"
    if done.exists(): return sym, -1
    def load(key, names):
        z = zipfile.ZipFile(io.BytesIO(get(WEB + key).content)); raw = z.read(z.namelist()[0])
        head = raw[:1].isalpha(); return pd.read_csv(io.BytesIO(raw), header=0 if head else None, names=None if head else names)
    fk = [k for k in ls(f"data/futures/um/monthly/fundingRate/{sym}/", "Key") if k.endswith(".zip")]
    f = [load(k, ["calc_time", "funding_interval_hours", "last_funding_rate"]) for k in fk]
    if f:
        f = pd.concat(f); f["calc_time"] = pd.to_datetime(f["calc_time"], unit="ms", utc=True); f.sort_values("calc_time").to_parquet(OUT / f"{sym}_funding.parquet", index=False)
    kk = [k for k in ls(f"data/futures/um/monthly/klines/{sym}/4h/", "Key") if k.endswith(".zip")]
    if not kk: return sym, 0
    d = []
    for k in kk:
        x = load(k, C); x.columns = C[:len(x.columns)]; d.append(x)
    d = pd.concat(d).drop(columns=["ignore", "close_time"]); d["open_time"] = pd.to_datetime(d["open_time"], unit="ms", utc=True)
    d = d.drop_duplicates("open_time").sort_values("open_time"); d.to_parquet(done, index=False); return sym, len(d)

if __name__ == "__main__":
    syms = [p.rstrip("/").split("/")[-1] for p in ls("data/futures/um/monthly/klines/", "Prefix")]
    syms = [s for s in syms if s.endswith("USDT") and s.isascii()]
    print(len(syms), "USDT perps", flush=True); t0 = time.time()
    with ThreadPoolExecutor(24) as ex:
        for i, (s, n) in enumerate(ex.map(one, syms)):
            if i % 50 == 0: print(i, s, n, round(time.time() - t0), flush=True)
    print("done", round(time.time() - t0))
