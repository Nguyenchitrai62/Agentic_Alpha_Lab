"""ordstyle.py dev | final OPT   (see PLAN.md)"""
import json, pickle, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parent; S = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
T = lambda s: pd.Timestamp(s, tz="UTC"); Y = [T(f"{y}-09-24") for y in range(2021, 2027)]; T0 = T("2021-07-01"); MK, TK, FUND = .0002, .00055, .0001 / 480

def minutes(s):
    d = R / ("data/raw/btc_intraday_20260924" if s == "BTCUSDT" else "data/raw/majors_intraday_20260924"); pat = "klines_1m_20*.parquet" if s == "BTCUSDT" else f"{s}_1m_20*.parquet"
    fs = sorted(d.glob(pat)) + sorted((R / "data/raw/majors_1m_oos_20261224").glob(f"{s}*.parquet")); fs = [f for f in fs if not any(f"_{y}" in f.name or f"1m_{y}" in f.name for y in (2019, 2020))]
    m = pd.concat([pd.read_parquet(f, columns=["open_time", "open", "high", "low", "close"]) for f in fs]); m["open_time"] = pd.to_datetime(m.open_time, utc=True); m = m.drop_duplicates("open_time").set_index("open_time").sort_index(); m = m[m.index >= T0]
    m = m.reindex(pd.date_range(T0, m.index[-1], freq="min")); c = m.close.ffill(); return tuple(m[k].fillna(c).to_numpy(float) for k in ("open", "high", "low", "close"))

def ticket(o, h, l, c, a, live, dead, ents, tps, sl, path):
    """ents = [(price, weight)], tps = [(price, weight)] reduce-only in order. Adds minute-close marks (hourly) to `path`; returns (pnl, end minute, filled, gross, kind) or None."""
    b0 = a + 16; seg = l[b0:live]; w = np.flatnonzero(seg < ents[0][0])
    if not len(w): return None
    i = b0 + int(w[0]); pend = list(ents); tp = [list(x) for x in tps]; q = {}; cash = 0.; units = 0.; exp = 0.; kind = "time"; last = 0.; W = 0.
    dead = min(dead, len(o) - 1)
    while i < dead:
        new = False
        while pend and i < live and l[i] < pend[0][0]:
            px, wt = pend.pop(0); u = wt / px; units += u; cash -= wt * (1 + MK); W += wt; new = True
        if units > 0:
            if l[i] <= sl: px = min(sl, o[i]) if not new else sl; cash += units * px * (1 - TK); units = 0; kind = "sl"; pend = []
            elif not new:
                while tp and units > 0 and h[i] > tp[0][0]:
                    u = min(units, tp[0][1]); cash += u * tp[0][0] * (1 - MK); units -= u; tp[0][1] -= u; kind = "tp"
                    if tp[0][1] <= 1e-15: tp.pop(0)
                    if units < 1e-15: units = 0.
            cash -= units * c[i] * FUND
        if (i + 1) % 60 == 0: v = cash + units * c[i]; path[i // 60] += v - last; last = v
        if units == 0 and (not pend or i >= live or not tp): break
        i += 1
    if units > 0: cash += units * o[i] * (1 - TK); units = 0; kind = "time"
    path[min(i, len(o) - 1) // 60] += cash - last; return cash, i, W, kind

def run(M, opt, clock, human):
    """Hourly P&L of the dip orders in shares of equity, trades, orders placed."""
    n = max(len(v[0]) for v in M.values()); path = np.zeros(n // 60 + 2); tr = []; orders = 0; step = 1440 if opt == "T2" else 240; first = clock * 60
    for s, (o, h, l, c) in M.items():
        g = np.arange(first, len(o) - 1, 240); r = pd.Series(o[g]).pct_change(); sg = r.rolling(360, min_periods=120).std().shift(1).to_numpy(); busy = -1
        for k, a in enumerate(g):
            if opt == "T2" and k % 6: continue
            if human and opt != "T2" and k % 6 > 3: continue
            if a < busy or not np.isfinite(sg[k]) or a + 240 >= len(o): continue
            p, e = o[a], sg[k]; w = lambda en, sl: .007 / ((en - sl) / en + .02)
            if opt[0] == "A":
                m = float(opt[1:]); orders += 2
                for z in (3, 4):
                    en = p * (1 - z * e); sl = en * (1 - 8 * e); W = w(en, sl); x = ticket(o, h, l, c, a, a + 239, a + 240, [(en, W)], [(en * (1 + m * e), W / en)], sl, path)
                    if x: tr.append((s, a, *x))
                continue
            u, E, P, SL, live, dead = (e, (3, 4), (2, 1), 11.5, 239, 240 if opt == "T1" else 1440) if opt != "T2" else (e * np.sqrt(6), (1.5, 2.25), (1., .5), 4.25, 1439, 4320)
            if SL * u > .9: continue
            en = [p * (1 - z * u) for z in E]; sl = p * (1 - SL * u); W = [w(q, sl) for q in en]; U = sum(b / q for b, q in zip(W, en)) / 2; orders += 2
            x = ticket(o, h, l, c, a, a + live, a + dead, list(zip(en, W)), [(p * (1 - z * u), U) for z in P], sl, path)
            if x:
                tr.append((s, a, *x)); 
                if opt != "T1": busy = x[1]
    t = pd.DataFrame(tr, columns=["s", "a", "pnl", "end", "W", "kind"]); t["t"] = T0 + pd.to_timedelta(t.a, unit="min"); ix = pd.date_range(T0, periods=len(path), freq="h"); return pd.Series(path, ix), t, orders / (n / 1440)

def book():
    r = pickle.load(open(R / "research/diagnostics/align4p/align4p_runs.pkl", "rb")); q = []
    for s in range(4): e = pd.Series(r[s]["BOOK"]["eq"], pd.to_datetime(r[s]["BOOK"]["t"], utc=True)); q.append(e.resample("h").last().ffill().pct_change())
    old = pd.concat(q, axis=1).mean(axis=1); u = pd.read_parquet(R / "research/diagnostics/oos_20261224/eq_run_2026-10-09_BOOK.parquet")["eq"]; return pd.concat([old, u.pct_change()]).fillna(0)
cut = lambda x, a, b: x[(x.index >= a) & (x.index < b)]
def st(x): q = (1 + x).cumprod(); d = float((1 - q / q.cummax().clip(lower=1)).max()); return dict(mo=round(100 * (q.iloc[-1] ** (730.5 / len(x)) - 1), 2), dd=round(100 * d, 1))
def to_dd(x, dd):
    a, b = 0., 12.
    for _ in range(40): k = (a + b) / 2; a, b = (k, b) if st(k * x)["dd"] < dd else (a, k)
    return a

if __name__ == "__main__":
    M = {s: minutes(s) for s in S}; print("minutes until", T0 + pd.Timedelta(minutes=len(M["BTCUSDT"][0]) - 1), flush=True); dev = sys.argv[1] == "dev"
    if dev: M = {s: tuple(x[:int((Y[4] - T0).total_seconds() // 60)] for x in v) for s, v in M.items()}
    B = .75 * book(); B = cut(B, Y[0], Y[4]) if dev else B; store = H / "runs.pkl"; res = {}
    opts = [(o, h) for h in (True, False) for o in ("A1.0", "A1.5", "T1", "T3")] + [("T2", True)] if dev else [(o, True) for o in ("A1.0", "A1.5", *sys.argv[2:])]
    D = {}
    for o, hu in opts:
        z = [run(M, o, c, hu) for c in range(4)]; x = pd.concat([q[0] for q in z], axis=1).mean(axis=1); t = pd.concat([q[1] for q in z]); D[o + ("H" if hu else "F")] = (x, t, np.mean([q[2] for q in z]), [q[0] for q in z]); print("ran", o, hu, len(t), flush=True)
    (H / f"runs_{sys.argv[1]}.pkl").write_bytes(pickle.dumps({k: (v[0], v[1], v[2]) for k, v in D.items()}))
    if dev:
        ref = max(("A1.0H", "A1.5H"), key=lambda k: st(cut(D[k][0], Y[0], Y[4]))["mo"]); dd = st(cut(D[ref][0], Y[0], Y[4]))["dd"]; print("A reference", ref, "own DD", dd)
        k = to_dd(B, 15); res["D"] = dict(mix=st(k * B), years=[st(cut(k * B, Y[i], Y[i + 1]))["mo"] for i in range(4)], orders_day=None, k=k)
        for n, (x, t, od, cl) in D.items():
            x = cut(x, Y[0], Y[4]); f = to_dd(x, dd); mix = B.add(f * x, fill_value=0); k = to_dd(mix, 15); t = t[(t.t >= Y[0]) & (t.t < Y[4])]
            res[n] = dict(alone=st(x), alone_years=[st(cut(x, Y[i], Y[i + 1]))["mo"] for i in range(4)], clocks=[st(cut(q, Y[0], Y[4]))["mo"] for q in cl], win=round(float((t.pnl > 0).mean()), 3), trades_year=round(len(t) / 16), kinds=t.kind.value_counts(normalize=True).round(2).to_dict(), f=f, k=k, mix=st(k * mix), years=[st(cut(k * mix, Y[i], Y[i + 1]))["mo"] for i in range(4)], orders_day=round(5 / 5 * od, 1))
    else:
        P = json.loads((H / "result_dev.json").read_text())
        for n, (x, t, od, cl) in D.items():
            p = P[n]; mix = p["k"] * B.add(p["f"] * x, fill_value=0); res[n] = {a: dict(mix=st(cut(mix, u, v)), dips=st(cut(p["k"] * p["f"] * x, u, v)), book=st(cut(p["k"] * B, u, v)), win=round(float((t[(t.t >= u) & (t.t < v)].pnl > 0).mean()), 3)) for a, u, v in (("last_year", Y[4], Y[5]), ("unseen", T("2026-10-09"), T("2026-12-23")))}
        res["D"] = {a: st(cut(P["D"]["k"] * B, u, v)) for a, u, v in (("last_year", Y[4], Y[5]), ("unseen", T("2026-10-09"), T("2026-12-23")))}
    for n, v in res.items(): print(n, json.dumps(v))
    (H / f"result_{sys.argv[1]}.json").write_text(json.dumps(res, indent=1))
