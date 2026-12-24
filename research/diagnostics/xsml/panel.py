"""Daily causal panel from the 4h store.  Row d: everything known at 00:00 UTC of day d; P = open of the 04:00 bar of day d."""
import json, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[3]; D = R / "data/raw/um_all_20261224"; H = Path(__file__).parent
info = requests.get("https://fapi.binance.com/fapi/v1/exchangeInfo", timeout=30).json()["symbols"]
drop = {s["symbol"] for s in info if s.get("underlyingType") not in (None, "COIN")} | {"USDCUSDT", "BTCDOMUSDT", "DEFIUSDT", "BLUEBIRDUSDT", "FOOTBALLUSDT", "BTCSTUSDT", "XAUUSDT", "XAGUSDT", "PAXGUSDT", "XAUTUSDT", "USDEUSDT", "FDUSDUSDT", "TUSDUSDT", "BUSDUSDT", "EURUSDT"}
def one(f):
    s = f.name[:-len("_4h.parquet")]
    x = pd.read_parquet(f); d = x.open_time.dt.floor("D"); g = x.groupby(d)
    o = g.agg(high=("high", "max"), low=("low", "min"), close=("close", "last"), qv=("quote_volume", "sum"), tb=("taker_quote", "sum"), tr=("trades", "sum"), n=("open", "size"))
    o.loc[o.n < 6, ["close"]] = np.nan                                                      # incomplete day = no signal from it
    m = x[x.open_time.dt.hour == 4]; o["p"] = pd.Series(m.open.to_numpy(float), index=m.open_time.dt.floor("D"))
    ff = D / f"{s}_funding.parquet"
    if ff.exists():
        q = pd.read_parquet(ff); c = q.calc_time.dt.round("min"); r = q.last_funding_rate.astype(float)
        o["f_sig"] = r.groupby(c.dt.floor("D")).sum()                                       # settlements of the calendar day (known at its end)
        o["f_hold"] = r.groupby((c - pd.Timedelta("4h1min")).dt.floor("D")).sum()          # settlements in (04:00 d, 04:00 d+1]
    return s, o
fs = [f for f in sorted(D.glob("*_4h.parquet")) if f.name[:-11] not in drop]
with ThreadPoolExecutor(4) as ex: z = dict(ex.map(one, fs))
p = pd.concat(z, names=["sym", "day"]).reset_index(); p.to_parquet(H / "panel.parquet", index=False)
print(p.sym.nunique(), "coins", len(p), "rows", p.day.min(), p.day.max(), "dropped", sorted(drop)[:60])
