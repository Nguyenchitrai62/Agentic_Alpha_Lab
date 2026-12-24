"""PLAN.md F: public Binance spot 1m candles 2017-08 .. 2020-02 (data.binance.vision, one thread, slow) -> data/raw/spot_1m_2017_20261225/<SYM>.parquet. Run with python -I."""
import io, sys, time, zipfile
from pathlib import Path
import pandas as pd, requests
R = Path(__file__).resolve().parents[3]; O = R / "data/raw/spot_1m_2017_20261225"; O.mkdir(parents=True, exist_ok=True); S = requests.Session(); MO = [str(p) for p in pd.period_range("2017-08", "2020-02", freq="M")]
SYM = "BNB BTC ETH XRP LTC NEO ADA EOS TRX ETC XLM IOTA ONT ICX NULS VET LINK WAVES ZRX BAT ZEC DASH XMR QTUM MATIC ATOM NANO OMG ZIL ENJ THETA ALGO DOGE FET HOT IOST".split()
C = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "num_trades", "taker_buy_volume", "taker_buy_quote_volume", "x"]
for s in SYM:
    p = O / f"{s}USDT.parquet"
    if p.exists(): continue
    rows, seen = [], False
    for m in MO:
        for k in range(5):
            try: r = S.get(f"https://data.binance.vision/data/spot/monthly/klines/{s}USDT/1m/{s}USDT-1m-{m}.zip", timeout=60)
            except requests.RequestException: time.sleep(5 * (k + 1)); continue
            if r.status_code in (200, 404): break
            time.sleep(10 * (k + 1))
        else: raise SystemExit(f"{s} {m} failed")
        time.sleep(.25)
        if r.status_code == 404: continue
        z = zipfile.ZipFile(io.BytesIO(r.content)); d = pd.read_csv(z.open(z.namelist()[0]), header=None, names=C)
        if str(d.open_time.iloc[0]) == "open_time": d = d.iloc[1:]
        rows.append(d[["open_time", "open", "high", "low", "close", "quote_volume", "taker_buy_quote_volume"]].astype(float))
    if not rows: print(s, "none", flush=True); continue
    d = pd.concat(rows); d["open_time"] = pd.to_datetime(d.open_time.astype("int64"), unit="ms", utc=True); d = d.drop_duplicates("open_time").sort_values("open_time"); d.to_parquet(p, index=False); print(s, len(d), str(d.open_time.iloc[0])[:16], str(d.open_time.iloc[-1])[:16], f"holes {1 - len(d) / ((d.open_time.iloc[-1] - d.open_time.iloc[0]).total_seconds() / 60 + 1):.2%}", flush=True)
