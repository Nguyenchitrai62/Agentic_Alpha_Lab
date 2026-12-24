"""fetch.py ann | yahoo | tradfi : exchange announcements, long daily history of US stocks / ETFs, 1h klines + funding of the stock / commodity perps (public data only)."""
import sys, time, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
O = Path(__file__).resolve().parents[3] / "data/raw/newsources_20261224"; S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (compatible; research-script)"
def get(u, **p):
    for k in range(6):
        try:
            r = S.get(u, params=p, timeout=60)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
            print(r.status_code, u[:80], flush=True); time.sleep(20 * (k + 1))
        except (requests.RequestException, ValueError) as e: time.sleep(5 * (k + 1))
    return None
def ann():
    rows = []
    for c, n in ((48, "listing"), (161, "delisting"), (49, "news")):
        for p in range(1, 200):
            j = get("https://www.binance.com/bapi/composite/v1/public/cms/article/list/query", type=1, catalogId=c, pageNo=p, pageSize=50); q = (j or {}).get("data", {}).get("catalogs") or []; a = q[0]["articles"] if q else []
            rows += [(n, x["releaseDate"], x["title"], x["code"]) for x in a]; time.sleep(.5)
            if len(a) < 50 and not a: break
        print(n, len(rows), flush=True)
    d = pd.DataFrame(rows, columns=["cat", "ms", "title", "code"]).drop_duplicates("code"); d["t"] = pd.to_datetime(d.ms, unit="ms", utc=True); d.to_parquet(O / "ann.parquet"); print(d.groupby("cat").t.agg(["size", "min", "max"]))
# large or heavily traded US names and ETFs that already existed in 2015 (written from memory of the 2015 lists, winners and losers alike), to limit survivorship bias
OLD = """AAPL MSFT GOOGL AMZN META XOM JNJ WFC GE JPM PG PFE VZ CVX KO T INTC MRK DIS CSCO ORCL PEP C BAC HD IBM CMCSA PM V MA GILD AMGN UNH MMM MCD MO BA HON CVS UPS NKE QCOM TXN SLB OXY COP HAL
MS GS AXP USB BMY LLY ABT MDT WMT TGT LOW COST SBUX F GM CAT DE UNP FDX LMT RTX GD EMR DOW DUK SO EXC NEE NVDA AMD MU AVGO AMAT LRCX KLAC ADI WDC STX MRVL ON NXPI TSLA NFLX BKNG ADBE CRM EBAY PYPL
BABA BIDU JD SHOP ZG YELP GRPN GPRO FSLR ENPH SEDG PLUG FCEL BLDP X CLF AA FCX NEM GOLD VALE RIO BHP CCL RCL NCLH AAL DAL UAL LUV M KSS GME BBBYQ AMC MSTR RIOT MARA CPRT REGN BIIB VRTX MRNA ILMN
SPY QQQ IWM DIA EEM EFA FXI EWJ EWZ EWY EWT GLD SLV USO UNG TLT HYG XLE XLF XLK XLV XLU XLP XLY XLI XLB SMH XBI KRE GDX TQQQ SQQQ SOXL SOXS UPRO SPXU TNA TZA""".split()
def yf(s):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}", period1=1230768000, period2=int(time.time()), interval="1d", events="div,split"); time.sleep(.4)
    try: r = j["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")} | {"adj": r["indicators"]["adjclose"][0]["adjclose"]}); d["date"] = pd.to_datetime(r["timestamp"], unit="s", utc=True); d["s"] = s; return d.dropna(subset=["open", "close"])
    except Exception as e: print("yahoo", s, type(e).__name__, flush=True); return None
def yahoo():
    with ThreadPoolExecutor(3) as p: z = [d for d in p.map(yf, OLD) if d is not None]
    d = pd.concat(z); d.to_parquet(O / "yahoo.parquet"); print(d.s.nunique(), len(d), d.date.min(), d.date.max())
def one(x):
    s, on = x; rows, a = [], on
    while True:
        j = get("https://fapi.binance.com/fapi/v1/klines", symbol=s, interval="1h", startTime=a, limit=1500); time.sleep(.3)
        if not j: break
        rows += j; a = j[-1][0] + 3600000
        if len(j) < 1500: break
    f = get("https://fapi.binance.com/fapi/v1/fundingRate", symbol=s, startTime=on, limit=1000) or []; time.sleep(.5)
    k = pd.DataFrame([r[:8] for r in rows], columns=["t", "open", "high", "low", "close", "vol", "ct", "qv"]).astype(float); k["s"] = s; f = pd.DataFrame(f); return k, f
def tradfi():
    j = [x for x in get("https://fapi.binance.com/fapi/v1/exchangeInfo")["symbols"] if x["contractType"] == "TRADIFI_PERPETUAL"]; pd.DataFrame([(x["symbol"], x["onboardDate"], x["underlyingType"]) for x in j], columns=["s", "on", "type"]).to_parquet(O / "tradfi_list.parquet")
    with ThreadPoolExecutor(3) as p: z = list(p.map(one, [(x["symbol"], x["onboardDate"]) for x in j]))
    k = pd.concat([a for a, _ in z]); f = pd.concat([b for _, b in z if len(b)]); k["t"] = pd.to_datetime(k.t, unit="ms", utc=True); f["t"] = pd.to_datetime(f.fundingTime, unit="ms", utc=True); f["fundingRate"] = f.fundingRate.astype(float); k.to_parquet(O / "tradfi_1h.parquet"); f[["symbol", "t", "fundingRate"]].to_parquet(O / "tradfi_funding.parquet"); print(k.s.nunique(), len(k), len(f), f.groupby("symbol").t.diff().median())
{"ann": ann, "yahoo": yahoo, "tradfi": tradfi}[sys.argv[1]]()
