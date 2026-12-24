"""U1 of PLAN.md. unlocks.py sel | conf. Scheduled cliffs only; share of the supply unlocked before that day."""
import json, sys, numpy as np, pandas as pd, requests
from pathlib import Path
R = Path(__file__).resolve().parents[3]; O = R / "data/raw/slowtrades_20261224"; D = R / "data/raw/um_all_20261224"; T = lambda s: pd.Timestamp(s, tz="UTC"); H4 = pd.Timedelta(hours=4); DAY = pd.Timedelta(days=1); IN, HED, ADV, SIZE, MAXN = .00155, .00055, .00005, .10, 10
lo, hi = (T("2021-09-24"), T("2025-09-24")) if sys.argv[1] == "sel" else (T("2025-09-24"), T("2026-11-28")); have = {p.name[:-11] for p in D.glob("*_4h.parquet")}
if not (O / "events.parquet").exists():
    g = {x["id"]: x["symbol"].upper() for x in requests.get("https://api.coingecko.com/api/v3/coins/list", timeout=60).json()}; U = json.load(open(O / "unlocks.json")); out = []
    for k, v in U.items():
        y = g.get(v.get("gecko_id") or ""); s = next((q for q in (f"{y}USDT", f"1000{y}USDT", f"1000000{y}USDT") if q in have), None)
        if not y or not s: continue
        t = {}
        for sec in (v.get("documentedData") or {}).get("data") or []:
            for p in sec["data"]: d = int(p["timestamp"]) // 86400; t[d] = t.get(d, 0) + float(p.get("unlocked") or 0)
        t = pd.Series(t).sort_index(); c = {}
        for e in v["metadata"].get("events") or []:
            if e.get("unlockType") == "cliff" and e.get("kind") == "scheduled": d = int(e["timestamp"]) // 86400; c[d] = c.get(d, 0) + sum(map(float, e["noOfTokens"][-1:]))
        for d, n in c.items():
            b = t[t.index < d]
            if len(b) and b.iloc[-1] > 0: out.append((s, pd.Timestamp(d * 86400, unit="s", tz="UTC"), n / b.iloc[-1]))
    pd.DataFrame(out, columns=["s", "day", "share"]).sort_values("day").to_parquet(O / "events.parquet")
E = pd.read_parquet(O / "events.parquet"); print("coins with a perp", E.s.nunique(), "cliffs", len(E), ">= 2 %", int((E.share >= .02).sum())); E = E[(E.share >= .02) & (E.day - 14 * DAY >= lo) & (E.day < hi)]
_b, _f = {}, {}
def bars(s):
    if s not in _b: _b[s] = pd.read_parquet(D / f"{s}_4h.parquet", columns=["open_time", "open", "high", "quote_volume"]).drop_duplicates("open_time").set_index("open_time").sort_index().astype(float)
    return _b[s]
def fund(s):
    if s not in _f:
        try: f = pd.read_parquet(D / f"{s}_funding.parquet"); r = [k for k in f.columns if "rate" in k.lower()][0]; t = [k for k in f.columns if "time" in k.lower()][0]; _f[s] = f.set_index(pd.to_datetime(f[t], utc=True))[r].astype(float)
        except Exception: _f[s] = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    return _f[s]
BT = bars("BTCUSDT").open
def trade(s, st, N=84):
    b = bars(s); x = b.loc[st:st + N * H4]
    if len(x) < 10 or x.index[0] != st or len(b.loc[:st]) < 180 or b.loc[st - 7 * DAY:st - H4].quote_volume.sum() < 7e6: return None
    e = x.open.iloc[0]; q = 1.; out = []; why = "time"; f = fund(s)
    for t in x.index[:-1]:
        pn = x.open[t + H4] if t + H4 in x.index else np.nan
        if x.high[t] >= 1.5 * e: p1 = max(1.5 * e, x.open[t]) * 1.005 / e; why = "stop"
        elif not np.isfinite(pn): p1 = q; why = "gone"
        else: p1 = pn / e
        k = f[(f.index > t) & (f.index <= t + H4)]; pay = max(ADV * q, -(k.sum() * q)); hg = BT.get(t + H4, np.nan) / BT.get(t, np.nan) - 1; out.append([t + H4, q - p1 - pay + (0 if np.isnan(hg) else hg) - ADV]); q = p1
        if why != "time": break
    out[0][1] -= IN + HED; out[-1][1] -= IN * q + HED; return out, why
pnl, live, res = {}, [], []
for s, d, h in E.itertuples(index=False):
    st = d - 14 * DAY; live = [z for z in live if z[0] > st]
    if len(live) >= MAXN or any(z[1] == s for z in live): continue
    z = trade(s, st)
    if z is None: continue
    live.append((z[0][-1][0], s)); res.append((st, s, h, sum(v for _, v in z[0]), z[1]))
    for t, v in z[0]: pnl[t] = pnl.get(t, 0) + SIZE * v
d = pd.DataFrame(res, columns="t s share ret why".split()); x = pd.Series(pnl).sort_index().resample("D").sum().reindex(pd.date_range(lo, hi, freq="D", inclusive="left"), fill_value=0); e = (1 + x).cumprod(); y = 100 * x.groupby((x.index - pd.DateOffset(months=8, days=23)).year).sum(); rng = np.random.default_rng(0); P = [s for s in sorted(have) if s not in ("BTCUSDT", "ETHUSDT")]; mc = []
for _ in range(25):
    c = []
    for t in d.t:
        for _k in range(40):
            w = trade(P[rng.integers(len(P))], t)
            if w: c.append(sum(v for _, v in w[0])); break
    mc.append(np.mean(c))
print("U1", json.dumps(dict(n=len(d), coins=int(d.s.nunique()), mean_pct=round(100 * d.ret.mean(), 2), median_pct=round(100 * d.ret.median(), 2), win=round(float((d.ret > 0).mean()), 2), t=round(float(d.ret.mean() / d.ret.std() * len(d) ** .5), 2), why=d.why.value_counts().to_dict(), mo=round(100 * (e.iloc[-1] ** (30.4 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 365 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1), years={int(k): round(float(v), 1) for k, v in y.items()}, n_year=d.groupby((d.t - pd.DateOffset(months=8, days=23)).dt.year).size().to_dict(), control_mean_p50_p95=[round(100 * float(v), 2) for v in np.percentile(mc, [50, 95])])))
