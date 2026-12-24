"""Public Bybit linear 1m candles since 2026-07-24 (one thread, slow); a second run adds only what is missing at the end."""
import time, requests, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; O = R / "data/raw/bybit_1m_oos_20261224"; O.mkdir(parents=True, exist_ok=True); a0 = int(pd.Timestamp("2026-07-24", tz="UTC").timestamp() * 1000); b0 = int(pd.Timestamp.now(tz="UTC").floor("4h").timestamp() * 1000); S = requests.Session()
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"):
    p = O / f"{s}_1m.parquet"
    old = pd.read_parquet(p) if p.exists() else None; rows, t = [], a0 if old is None else int(old.open_time.max()) + 60000
    if t >= b0: continue
    while t < b0:
        for k in range(6):
            try:
                j = S.get("https://api.bybit.com/v5/market/kline", params=dict(category="linear", symbol=s, interval="1", start=t, end=min(t + 999 * 60000, b0), limit=1000), timeout=20).json()
                if j.get("retCode") == 0: break
            except Exception: pass
            time.sleep(5 * (k + 1))
        else: raise SystemExit(f"{s} failed at {t}")
        rows += j["result"]["list"]; t += 1000 * 60000; time.sleep(.12)
    d = pd.DataFrame(rows).iloc[:, :5]; d.columns = ["open_time", "open", "high", "low", "close"]; d = d.astype({"open_time": "int64", **{c: float for c in ("open", "high", "low", "close")}}).drop_duplicates("open_time").sort_values("open_time"); d = pd.concat([old, d[d.open_time < b0]]); d.to_parquet(p, index=False); print(s, len(d), "expected", (b0 - a0) // 60000, flush=True)
