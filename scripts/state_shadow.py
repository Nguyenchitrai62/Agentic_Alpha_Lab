"""Prospective feed of the market-state model (research/diagnostics/market_state): public data only, no orders.

  python scripts/state_shadow.py fetch            bring data/raw/state_live up to now
  python scripts/state_shadow.py freeze           fit and store the model of the anchor 2026-09-24 (once)
  python scripts/state_shadow.py run [start end]  shares for every hour -> artifacts/research/state_shadow/shares.parquet

The table of states is made by the research code itself (state.py up to "# A"), fed with the research stores plus the rows fetched here.
"""
from __future__ import annotations

import gc
import io
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "data/raw/state_live"
OUT = ROOT / "artifacts/research/state_shadow"
MODEL = ROOT / "models/frozen/market_state_20260924.pkl"
SRC = ROOT / "research/diagnostics/market_state/state.py"
BARS = ROOT / "artifacts/kaggle_trader2/data/bars.npz"
SYMS = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
FAPI, ARCH = "https://fapi.binance.com", "https://data.binance.vision/data/futures/um"
CUT = pd.Timestamp("2026-09-24", tz="UTC")
S = requests.Session()
utc = lambda x, **k: pd.to_datetime(x, utc=True, **k).astype("datetime64[ns, UTC]")
ms = lambda t: int(pd.Timestamp(t).timestamp() * 1000)


def get(url, raw=False, **params):
    for i in range(4):
        try:
            r = S.get(url, params=params, timeout=40)
            if r.status_code == 404 or r.status_code == 400:
                return None
            if r.status_code in (418, 429):
                time.sleep(65)
                continue
            r.raise_for_status()
            time.sleep(0.25)
            return r.content if raw else r.json()
        except requests.RequestException:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"no answer from {url}")


def swap(tmp, p):
    for i in range(20):  # Windows: a scanner may hold the old file for a moment
        try:
            return tmp.replace(p)
        except PermissionError:
            time.sleep(0.3)
    tmp.replace(p)


def add(name, new, key):
    """Append rows to data/raw/state_live/<name>.parquet, newest version of a stamp wins."""
    if new is None or not len(new):
        return
    p = LIVE / f"{name}.parquet"
    if p.exists():
        new = pd.concat([pd.read_parquet(p), new])
    new = new.drop_duplicates(key, keep="last").sort_values(key).reset_index(drop=True)
    tmp = p.with_suffix(".tmp")
    new.to_parquet(tmp)
    swap(tmp, p)


def last(name, key, default):
    p = LIVE / f"{name}.parquet"
    return utc(pd.read_parquet(p, columns=[key])[key]).max() if p.exists() else pd.Timestamp(default, tz="UTC")


def unzip(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return z.read(z.namelist()[0])


def fetch():
    LIVE.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz="UTC").floor("min")
    names = [str(x) for x in np.load(BARS)["names"]]
    listed = {x["symbol"] for x in get(f"{FAPI}/fapi/v1/exchangeInfo")["symbols"] if x["status"] == "TRADING"}
    for s in names:  # hourly candles: opens for the 4 h bars, closes for the Coinbase premium
        if s not in listed:
            continue
        a = last(f"k1h_{s}", "open_time", "2025-11-20" if s in SYMS else "2026-06-20")
        while a < now - pd.Timedelta(hours=1):
            j = get(f"{FAPI}/fapi/v1/klines", symbol=s, interval="1h", startTime=ms(a), limit=1500)
            if not j:
                break
            d = pd.DataFrame([(x[0], float(x[1]), float(x[4]), x[6]) for x in j], columns=["open_time", "open", "close", "close_time"])
            d["open_time"], d["close_time"] = utc(d.open_time, unit="ms"), utc(d.close_time, unit="ms")
            add(f"k1h_{s}", d, "open_time")
            b = d.open_time.max()
            if b <= a or len(j) < 1500:
                break
            a = b
    for s in names:  # funding of the coins the research table knows
        old = ROOT / (f"data/raw/binance_premium_20260928/{s}_funding.parquet" if s in SYMS else f"data/raw/xs_universe_20260924/{s}_funding.parquet")
        if s in listed and old.exists():
            j = get(f"{FAPI}/fapi/v1/fundingRate", symbol=s, startTime=ms(last(f"fund_{s}", "t", "2026-08-25")), limit=1000)
            if j:
                add(f"fund_{s}", pd.DataFrame({"t": utc([x["fundingTime"] for x in j], unit="ms"), "rate": [float(x["fundingRate"]) for x in j]}), "t")
    for s in SYMS:
        have = last(f"metrics_{s}", "create_time", "2026-09-24")
        for day in pd.date_range(have.floor("D"), now.floor("D") - pd.Timedelta(days=1), freq="D"):  # daily archive, a day late
            b = get(f"{ARCH}/daily/metrics/{s}/{s}-metrics-{day:%Y-%m-%d}.zip", raw=True)
            if b:
                d = pd.read_csv(io.BytesIO(unzip(b)))
                # the archive now stamps the end of the 5 minutes; the research store (2024 on) and the API stamp the start
                d["create_time"] = utc(d.create_time) - pd.Timedelta(minutes=5)
                add(f"metrics_{s}", d, "create_time")
        a = max(last(f"metrics_{s}", "create_time", "2026-09-24"), now - pd.Timedelta(days=3))  # the rest from the API
        parts = {}
        for ep, f, c in (("openInterestHist", "sumOpenInterest", "sum_open_interest"), ("topLongShortPositionRatio", "longShortRatio", "sum_toptrader_long_short_ratio"),
                         ("globalLongShortAccountRatio", "longShortRatio", "count_long_short_ratio"), ("takerlongshortRatio", "buySellRatio", "sum_taker_long_short_vol_ratio")):
            j = []
            for q in (a, a + pd.Timedelta(hours=41)):
                if q < now:
                    j += get(f"{FAPI}/futures/data/{ep}", symbol=s, period="5m", startTime=ms(q), endTime=ms(min(q + pd.Timedelta(hours=41), now)), limit=500) or []
            parts[c] = pd.Series({x["timestamp"]: float(x[f]) for x in j}, dtype=float)
        d = pd.DataFrame(parts).rename_axis("create_time").reset_index()
        if len(d):
            d["create_time"], d["symbol"] = utc(d.create_time, unit="ms"), s
            add(f"metrics_{s}", d[d.create_time > a], "create_time")
        a = last(f"prem_{s}", "open_time", "2026-09-26")
        for m in pd.period_range(a.tz_localize(None).to_period("M"), now.tz_localize(None).to_period("M"), freq="M"):
            if m.end_time.tz_localize("UTC") > now or (a - m.start_time.tz_localize("UTC")).days > 25:
                continue
            b = get(f"{ARCH}/monthly/premiumIndexKlines/{s}/1m/{s}-1m-{m}.zip", raw=True)
            if b:
                d = pd.read_csv(io.BytesIO(unzip(b)), header=None)
                d = d[pd.to_numeric(d[0], errors="coerce").notna()]
                d = pd.DataFrame({"open_time": utc(d[0].astype("int64"), unit="ms"), "close": d[4].astype(float)})
                add(f"prem_{s}", d, "open_time")
        a = last(f"prem_{s}", "open_time", "2026-09-26")
        while a < now - pd.Timedelta(minutes=2):
            j = get(f"{FAPI}/fapi/v1/premiumIndexKlines", symbol=s, interval="1m", startTime=ms(a), limit=1500)
            d = pd.DataFrame([(x[0], float(x[4])) for x in j or [] if x[0] + 60_000 <= ms(now)], columns=["open_time", "close"])
            if not len(d):
                break
            d["open_time"] = utc(d.open_time, unit="ms")
            add(f"prem_{s}", d, "open_time")
            b = d.open_time.max()
            if b <= a:
                break
            a = b
    a = last("dvol", "avail_utc", "2026-09-20") - pd.Timedelta(hours=3)
    while a < now:
        e = min(a + pd.Timedelta(hours=900), now)
        j = get("https://www.deribit.com/api/v2/public/get_volatility_index_data", currency="BTC", resolution=3600, start_timestamp=ms(a), end_timestamp=ms(e))["result"]["data"]
        d = pd.DataFrame([(x[0], x[4]) for x in j if x[0] + 3_600_000 <= ms(now)], columns=["avail_utc", "dvol_close"])
        if len(d):
            d["avail_utc"] = utc(d.avail_utc, unit="ms") + pd.Timedelta(hours=1)
            add("dvol", d, "avail_utc")
        a = e
    j = get("https://api-pub.bitfinex.com/v2/stats1/pos.size:1h:tBTCUSD:long/hist", limit=5000, sort=-1)
    add("bitfinex", pd.DataFrame({"t": utc([x[0] for x in j], unit="ms"), "BTC_long": [float(x[1]) for x in j]}), "t")


def tables(end):
    """Namespace of state.py up to its questions, on the stores plus the live rows; also the bars extended to `end`."""
    z = dict(np.load(BARS))
    names, e0 = [str(x) for x in z["names"]], int(z["T"].max())
    grow = {k: [] for k in ("T", "coin", "clock", "ret", "sig")}
    own, mk = {}, {c: {} for c in range(4)}
    for si, s in enumerate(names):
        p = LIVE / f"k1h_{s}.parquet"
        if not p.exists():
            continue
        k = pd.read_parquet(p)
        k = k[utc(k.open_time) <= end]
        o = pd.Series(k.open.to_numpy(float), utc(k.open_time).astype("int64") // 60_000_000_000)
        for c in range(4) if si < 5 else (si % 4,):
            g = np.arange(((o.index[0] - c * 60) // 240 + 1) * 240 + c * 60, o.index[-1] + 1, 240)
            op = o.reindex(g).to_numpy()
            r = pd.Series(op).pct_change(fill_method=None)
            sg = r.rolling(360, min_periods=240).std().to_numpy()
            if si < 5:
                pc = lambda n: pd.Series(op).pct_change(n, fill_method=None).to_numpy() / sg / n ** 0.5
                own[(si, c)] = pd.DataFrame(np.c_[pc(6), pc(18), pc(42), pc(168), np.log(np.maximum(sg / pd.Series(sg).rolling(1080, min_periods=360).median().to_numpy(), 1e-3))], g)
                mk[c][si] = pd.DataFrame({"a": r.to_numpy() / sg, "b": pc(6)}, g)
            old = z["T"][(z["coin"] == si) & (z["clock"] == c)]
            if not len(old):
                continue
            j = np.flatnonzero(g > old.max())
            q = np.flatnonzero((z["coin"] == si) & (z["clock"] == c))[-1]  # the last stored bar had no next open yet
            if z["ret"][q] == 0 and old.max() in g and len(j):
                i = int(np.searchsorted(g, old.max()))
                z["ret"][q] = np.nan_to_num(op[i + 1] / op[i] - 1) if i + 1 < len(op) else 0.0
            for kk, v in (("T", g[j]), ("coin", np.full(len(j), si)), ("clock", np.full(len(j), c)), ("ret", np.nan_to_num(np.r_[op[1:] / op[:-1] - 1, np.nan][j])), ("sig", sg[j])):
                grow[kk].append(v)
    for c in range(4):
        m = {x: pd.concat([d[x] for d in mk[c].values()], axis=1).mean(axis=1) for x in "ab"}
        for si in range(5):
            own[(si, c)] = pd.concat([own[(si, c)].iloc[:, :4], m["a"], m["b"], own[(si, c)].iloc[:, 4]], axis=1).clip(-6, 6)
    z2 = {k: np.concatenate([z[k], *grow[k]]).astype(z[k].dtype) for k in grow}
    od = np.lexsort((z2["T"], z2["clock"], z2["coin"]))
    z2 = {k: v[od] for k, v in z2.items()} | {"names": z["names"], "anchors": z["anchors"]}
    rp, nl = pd.read_parquet, np.load

    def reader(p, columns=None, **k):
        n = Path(p).name
        live, key, ren = None, None, {}
        if "dvol" in n:
            live, key = "dvol", "avail_utc"
        elif "_metrics" in n:
            live, key = f"metrics_{n.split('_')[0]}", "create_time"
        elif "premium_1m" in n:
            live, key = f"prem_{n.split('_')[0]}", "open_time"
        elif "_funding" in n:
            s = n.split("_")[0]
            live, key = f"fund_{s}", "calc_time" if s in SYMS else "fundingTime"
            ren = {"t": key, "rate": "last_funding_rate" if s in SYMS else "fundingRate"}
        elif n == "klines_1h.parquet":
            live, key = "k1h_BTCUSDT", "open_time"
        d = rp(p, columns=columns, **k)
        if "margin" in n:
            q = rp(LIVE / "bitfinex.parquet").set_index("t")
            d.index = utc(d.index)
            return pd.concat([d, q[q.index > d.index.max()]])
        if live is None or not (LIVE / f"{live}.parquet").exists():
            return d
        q = rp(LIVE / f"{live}.parquet").rename(columns=ren)
        d[key], q[key] = utc(d[key]), utc(q[key])
        return pd.concat([d, q[q[key] > d[key].max()][[c for c in d.columns if c in q]]], ignore_index=True)
    src = SRC.read_text(encoding="utf-8").replace("Path(__file__).resolve()", f"Path(r'{SRC}')")
    src = src[:src.index("# A\n")]
    a = 'pd.Timestamp("2026-09-24" if LAST else "2025-09-24", tz="UTC")'
    assert src.count(a) == 1
    ns, argv = {"END_": (end + pd.Timedelta(hours=1)).floor("h")}, sys.argv
    pd.read_parquet, np.load, sys.argv = reader, lambda p, *a_, **k: z2 if Path(p) == BARS else nl(p, *a_, **k), ["state.py", "last"]
    try:
        exec(compile(src.replace(a, "END_"), "state", "exec"), ns)
    finally:
        pd.read_parquet, np.load, sys.argv = rp, nl, argv
    return ns, own, e0


def shares(start, end):
    """{T, coin, long, short}: share of the wanted trend position at every hour start .. end for the five majors"""
    import joblib
    ns, own, _ = tables(end)
    m = joblib.load(MODEL)
    out = []
    for si in range(5):
        for c in range(4):
            o = own[(si, c)]
            t = o.index[(o.index >= ms(start) // 60_000) & (o.index <= ms(end) // 60_000)].to_numpy("int64")
            if not len(t):
                continue
            r = {"T": t, "coin": si, "clock": c}
            for side, n in ((1.0, "long"), (-1.0, "short")):
                X = ns["state"](t, np.full(len(t), si), o.loc[t].to_numpy("float32"), np.full(len(t), side))
                r[n] = np.mean([np.clip(1 + 0.5 * (f.predict(X) - mu) / sd, 0, 1.5) for f, mu, sd in m], axis=0)
                r[f"missing_{n}"] = np.isnan(X).mean(1)
            out.append(pd.DataFrame(r))
    return pd.concat(out, ignore_index=True)


def freeze():
    """state.py's model A for the anchor 2026-09-24: training rows end 7 days before it."""
    import joblib
    src = SRC.read_text(encoding="utf-8").replace("Path(__file__).resolve()", f"Path(r'{SRC}')")
    src = src[:src.index('for kind in ("GB", "GB2") if LAST')]
    cut = ms(CUT) // 60_000 - 10_080
    a = "(T < A[4]) & (mj | (np.arange(n) % 3 == 0))"  # the research run stops the teacher rows at the anchor of 2025; here they go up to the cut
    assert src.count(a) == 1
    src = src.replace(a, f"(T < {cut}) & (mj | (np.arange(n) % 3 == 0))")
    argv, sys.argv, ns = sys.argv, ["state.py", "last"], {}
    try:
        exec(compile(src, "state", "exec"), ns)
    finally:
        sys.argv = argv
    tr = ns["TA"] + 1440 < cut
    from sklearn.ensemble import HistGradientBoostingRegressor
    m = []
    for seed in (0, 1):
        f = HistGradientBoostingRegressor(max_depth=4, learning_rate=0.03, max_iter=300, min_samples_leaf=1000, l2_regularization=5.0, random_state=seed)
        f.fit(ns["XA"][tr], ns["yA"][tr], np.where(ns["real"][tr], 4.0, 1.0))
        g = f.predict(ns["XA"][tr])
        m.append((f, float(g.mean()), max(float(g.std()), 1e-6)))
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(m, MODEL)
    print("frozen on", int(tr.sum()), "rows up to", pd.to_datetime(int(ns["TA"][tr].max()) * 60, unit="s"))


def run(start=None, end=None):
    OUT.mkdir(parents=True, exist_ok=True)
    end = pd.Timestamp(end, tz="UTC") if end else pd.Timestamp.now(tz="UTC").floor("h")
    start = pd.Timestamp(start, tz="UTC") if start else end - pd.Timedelta(days=3)
    d = shares(start, end)
    d["made_at"] = pd.Timestamp.now(tz="UTC")
    p = OUT / "shares.parquet"
    if p.exists():  # a share already logged is never replaced
        d = pd.concat([pd.read_parquet(p), d]).drop_duplicates(["T", "coin", "clock"], keep="first")
    d = d.sort_values(["T", "coin"]).reset_index(drop=True)
    d.to_parquet(p.with_suffix(".tmp"))
    swap(p.with_suffix(".tmp"), p)
    print(len(d), "rows to", pd.to_datetime(int(d["T"].max()) * 60, unit="s"), "| missing inputs in the last rows", round(float(d.missing_long.tail(5).mean()), 3))
    gc.collect()


if __name__ == "__main__":
    {"fetch": fetch, "freeze": freeze, "run": run}[sys.argv[1]](*sys.argv[2:])
