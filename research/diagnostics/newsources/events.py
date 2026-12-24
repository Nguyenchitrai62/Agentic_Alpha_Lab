"""E1-E3 of PLAN.md. events.py sel | conf ROW"""
import json, re, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend")); import model as m
R = H.parents[2]; T = lambda s: pd.Timestamp(s, tz="UTC"); D = R / "data/raw/um_all_20261224"; H4 = pd.Timedelta(hours=4); IN, HED, ADV, SIZE, MAXN, N = .00155, .00055, .00005, .10, 10, 42
lo, hi = (T("2021-09-24"), T("2025-09-24")) if sys.argv[1] == "sel" else (T("2025-09-24"), T("2026-12-16")); a = pd.read_parquet(R / "data/raw/newsources_20261224/ann.parquet").sort_values("t"); have = {p.name[:-11] for p in D.glob("*_4h.parquet")}
SKIP = set("BINANCE WILL DELIST LIST THE AND ON TO WITH TAG SEED MONITORING INCLUDE EXTEND REMOVE FOR USDT USDC BUSD FDUSD TUSD BTC ETH BNB TRY EUR INTRODUCING LAUNCHPOOL LAUNCHPAD USD USDS FUTURES NEW AI UTC APPLIED TOKENS TOKEN MARGIN SPOT EARN HODLER AIRDROPS PERPETUAL NOTICE OF ALPHA".split())
def names(x):
    x = re.sub(r"\b20\d\d-\d\d-\d\d\b.*", "", x); return [k for k in re.findall(r"\b[A-Z0-9]{2,12}\b", x) if k not in SKIP and not k.isdigit()]
ti = a.title; low = ti.str.lower(); fut = low.str.contains("futures|perpetual|margin|pairs|options|trading pair")
SEL = dict(E1=low.str.startswith("binance will delist") & ~fut, E2=low.str.contains("monitoring tag") & low.str.contains("extend|include|add") & ~low.str.contains("^binance will remove"), E3=(a.cat == "listing") & low.str.contains("will list") & ~fut)
_b = {}
def bars(s):
    if s not in _b: _b[s] = pd.read_parquet(D / f"{s}_4h.parquet", columns=["open_time", "open", "high", "quote_volume"]).drop_duplicates("open_time").set_index("open_time").sort_index().astype(float)
    return _b[s]
BT = bars("BTCUSDT").open
def fund(s):
    try: f = pd.read_parquet(D / f"{s}_funding.parquet"); c = [k for k in f.columns if "rate" in k.lower()][0]; t = [k for k in f.columns if "time" in k.lower()][0]; f = f.set_index(pd.to_datetime(f[t], utc=True))[c].astype(float); return f
    except Exception: return pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
_f = {}
def trade(s, t0):
    """Short from the first 4h open at least 5 minutes after t0, 42 bars; per-bar returns incl. BTC hedge; None if not tradable."""
    b = bars(s); st = (t0 + pd.Timedelta(minutes=5)).ceil("4h"); x = b.loc[st:st + N * H4]
    if len(x) < 3 or x.index[0] != st or b.loc[:st - H4].tail(42).quote_volume.sum() < 7e6: return None
    _f.setdefault(s, fund(s)); e = x.open.iloc[0]; h0 = BT.get(st); q = 1.; out = []; why = "time"
    for t in x.index[:-1]:
        pn = x.open[t + H4] if t + H4 in x.index else np.nan
        if x.high[t] >= 1.5 * e: p1 = max(1.5 * e, x.open[t]) * 1.005 / e; why = "stop"
        elif not np.isfinite(pn): p1 = q; why = "gone"
        else: p1 = pn / e
        f = _f[s]; k = f[(f.index > t) & (f.index <= t + H4)]; pay = max(ADV * q * 1., -(k.sum() * q)) if len(k) else ADV * q; hg = BT.get(t + H4, np.nan) / BT.get(t, np.nan) - 1; out.append([t + H4, q - p1 - pay + (0 if np.isnan(hg) else hg) - ADV]); q = p1
        if why != "time": break
    out[0][1] -= IN + HED; out[-1][1] -= IN * q + HED; return st, out, why
def book(ev):
    pnl = {}; live = []; res = []
    for t0, s in ev:
        live = [z for z in live if z > t0]
        if len(live) >= MAXN: continue
        z = trade(s, t0)
        if z is None: continue
        st, o, why = z; live.append(o[-1][0]); res.append((t0, s, sum(v for _, v in o), why))
        for t, v in o: pnl[t] = pnl.get(t, 0) + SIZE * v
    return pd.Series(pnl).sort_index() if pnl else pd.Series(dtype=float), pd.DataFrame(res, columns=["t", "s", "ret", "why"])
def st(x):
    x = x.resample("D").sum().reindex(pd.date_range(lo, hi, freq="D", inclusive="left"), fill_value=0); e = (1 + x).cumprod(); n = len(x) / 30.4; return dict(mo=round(100 * (e.iloc[-1] ** (1 / n) - 1), 2), sharpe=round(float(x.mean() / x.std() * 365 ** .5), 2), dd=round(100 * float((1 - e / e.cummax().clip(lower=1)).max()), 1)), x
first = {}
def age(s): first.setdefault(s, bars(s).index[0]); return first[s]
g2 = m.g2(); rng = np.random.default_rng(0); res = {}
for r in (("E1", "E2", "E3") if sys.argv[1] == "sel" else sys.argv[2:]):
    z = a[SEL[r] & (a.t >= lo) & (a.t < hi)]; ev = [(t, s) for t, x in zip(z.t, z.title) for k in dict.fromkeys(names(x)) for s in ([f"{k}USDT"] if f"{k}USDT" in have else [f"1000{k}USDT"] if f"1000{k}USDT" in have else [])]; x, d = book(ev)
    if not len(d): print(r, "no trades of", len(z), "notices"); continue
    s, dy = st(x)
    y = d.assign(y=(d.t - pd.DateOffset(months=8, days=23)).dt.year); mc = []
    pool = [q for q in sorted(have) if q not in ("BTCUSDT", "ETHUSDT")]
    for _ in range(40):
        c = []
        for t in d.t:
            for _k in range(30):
                q = pool[rng.integers(len(pool))]
                if age(q) + pd.Timedelta(days=90) < t:
                    w = trade(q, t)
                    if w: c.append(sum(v for _, v in w[1])); break
        mc.append(np.mean(c))
    yr = dy.groupby((dy.index - pd.DateOffset(months=8, days=23)).year).sum() * 100; G = pd.concat([dy, g2.resample("D").sum()], axis=1).dropna(); res[r] = s | dict(notices=len(z), n=len(d), win=round(float((d.ret > 0).mean()), 3), mean_pct=round(100 * d.ret.mean(), 2), median_pct=round(100 * d.ret.median(), 2), t=round(float(d.ret.mean() / d.ret.std() * len(d) ** .5), 2), why=d.why.value_counts().to_dict(), years={int(k): round(float(v), 1) for k, v in yr.items()}, n_year=y.groupby("y").size().to_dict(), control_p50_p95=[round(100 * float(v), 2) for v in np.percentile(mc, [50, 95])], corr_g2=round(float(G.corr().iloc[0, 1]), 2)); print(r, json.dumps(res[r]), flush=True); print(d.sort_values("ret").iloc[[0, 1, len(d) // 2, -2, -1]].to_string())
(H / f"events_{sys.argv[1]}.json").write_text(json.dumps(res, indent=1, default=str))
