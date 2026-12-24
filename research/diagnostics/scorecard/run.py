"""Trading scorecard of the pipelines in use (2026-12-24). No choice is made here. run.py history <clock> | unseen | report
G2 / C2 = four clocks, 1/4 of the capital each. M5h / M1 = as a person trades them, one clock per account: metrics per account, then averaged.
Daily equity (UTC days), 365 days a year, risk-free rate 0. Trade figures after fees, before funding; money-weighted (size x result)."""
import torch  # noqa: F401
import importlib.util, json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "research/diagnostics/phase_offset_full")]
def load(n, p, f=lambda s: s): m = type(sys)(n); m.__file__ = str(ROOT / p); exec(compile(f((ROOT / p).read_text(encoding="utf-8")), m.__file__, "exec"), m.__dict__); return m
def keep(s): assert s.count("        del ev\n") == 1; return s.replace("        del ev\n", "        out[tagv]['ev'] = ev; del ev\n")
P = [("5y", "2021-09-24", "2026-09-23"), ("last", "2025-09-24", "2026-09-23")]; hist = None
def trades(ev):
    global hist; hist = hist or load("histsc", "backend/history_tm.py"); return [(o[1], o[4], o[8], o[13]) for o in hist.build_orders(ev) if o[13] is not None]
def dips(ev):  # G2 ladder: several bids per coin at once, so by each exit event
    return [("dip", int(pd.Timestamp(e["t"]).value // 10**6), abs(e["weight"]), 100 * float(e["ret"])) for e in ev if e["kind"] in ("rung_tp", "rung_sl", "rung_timeout") and "ret" in e]
def pack(run, ev): return dict(t=run["t"], eq=run["eq"], eq_min=run["eq_min"], tr=[x for x in trades(ev) if x[0] == "book"] + dips(ev))


def robot(k):
    N = load("g2n", "research/diagnostics/g2noise/run.py", keep); f1 = json.loads((N.DS / "fits.json").read_text())["D1"]; f2 = json.loads((N.CH / "fits.json").read_text()); r = N.run_shift(k, ["REF#x", "C2#x"], "last", f1, f2)[1]; out = {"G2": pack(r["REF#x"]["run"], r["REF#x"]["ev"]), "C2": pack(r["C2#x"]["run"], r["C2#x"]["ev"])}; return out


def history(k):
    if len(sys.argv) > 3: out = pickle.loads((H / f"hist_{k}.pkl").read_bytes())  # manual rows only
    else: out = robot(k)
    C = load("m4c", "research/diagnostics/manual4c/run.py", lambda s: s.replace('x["fills"] =', 'x["ev"] = ev; x["fills"] =').replace("(R.DEV1 if last else R.DEV0)]", "R.DEV0]")); r = C.run_shift(k, ["M5h#x", "M1#x"], True); out |= {n: pack(r[n + "#x"], r[n + "#x"]["ev"]) for n in ("M5h", "M1")}; (H / f"hist_{k}.pkl").write_bytes(pickle.dumps(out))


def unseen():
    import prospective_g2 as pg
    start, end = pd.Timestamp("2026-10-09", tz="UTC"), pd.Timestamp("2026-12-23", tz="UTC"); sc = pg.harness(); so = sc.scorer(start); w, _ = pg.books(end, start); f = pg.c2_feed(start, end, so.SYMS); out = {}
    C = load("m4u", "research/diagnostics/manual4c/run.py"); fw = pg._load("fws", "scripts/forward_v205.py"); a, b = fw.live_books("v240_O1"), fw.live_books("v285_CB"); bars = pd.date_range(start - pd.Timedelta(days=9), end - pg.H4, freq="4h"); w2 = .8 * a.loc[bars] + .2 * b.loc[bars]; M = {k: v[v.index < end] for k, v in so.load_minutes(end).items()}
    ms = lambda t: int(pd.Timestamp(t).value // 10**6)
    for k in range(4):
        ph = pg._phase((k, start, end, w, {"c2": f}, {"G2": {"agents": True}, "C2": {"agents": True, "feed": "c2"}}))[1]; out[k] = {n: dict(t=x["t"], eq=x["eq"], eq_min=x["eq_min"], tr=[("dip", ms(t), np.nan, 100 * r) for t, _, r in x["rungs"]] + [("book", ms(t), np.nan, 100 * r) for t, r in x["book"]]) for n, x in ph.items()}
        pof, hi, v221, v216, cap = C.setup(f"s{k}"); l0, l1 = start + pd.Timedelta(hours=k), end + pd.Timedelta(hours=k); v221.eu.v110.START, v221.eu.v110.END = l0, l1; grid = pd.date_range((start - pd.Timedelta(days=so.WARM_DAYS)).floor("4h") + pd.Timedelta(hours=k), l1 + pg.H4, freq="4h")
        opens, prep = pof.prep_idx(M, grid, k, so.SYMS); idx, cols = prep["idx"], list(prep["cols"]); ag = sc.agent_hooks(k, idx, cols, l0, M); B = w2.reindex(idx, method="ffill").fillna(0.0)[cols]
        for n in ("M5h", "M1"): x = C.one(pof, hi, v221, v216, prep, opens, idx, cols, B, k, n, "x", l0, l1, cap, ag); out[k][n] = pack(x, [e for e in x["ev"] if pd.Timestamp(e["t"]) >= l0])
    (H / "unseen.pkl").write_bytes(pickle.dumps(out))


def stats(e, mn, tr, a, b):
    """e, mn = 4h equity and its 1m low on a common grid; tr = trades of the account."""
    s = e[(e.index >= a) & (e.index <= b)]; m = mn.reindex(s.index) / s.iloc[0]; s = s / s.iloc[0]; d = s.resample("1D").last().ffill(); r = d.pct_change().dropna(); pk = s.cummax(); under = (s < pk); yrs = (s.index[-1] - s.index[0]).days / 365
    dd = 100 * float((1 - np.minimum(s, m) / pk).max()); g = under.ne(under.shift()).cumsum(); longest = max([(x.index[-1] - x.index[0]).days for _, x in s[under].groupby(g[under])] or [0]); mo = s.resample("ME").last().pct_change().dropna() if yrs > .5 else pd.Series([np.nan]); roi = 100 * float(s.iloc[-1] - 1); cagr = 100 * (float(s.iloc[-1]) ** (1 / yrs) - 1)
    o = dict(roi=roi, monthly=100 * (float(s.iloc[-1]) ** (1 / (12 * yrs)) - 1), cagr=cagr, dd=dd, sharpe=float(r.mean() / r.std() * 365 ** .5), sortino=float(r.mean() / np.sqrt((np.minimum(r, 0) ** 2).mean()) * 365 ** .5), calmar=cagr / dd, vol=100 * float(r.std()) * 365 ** .5, pf_day=float(r[r > 0].sum() / -r[r < 0].sum()), under_days=longest, pos_months=100 * float((mo > 0).mean()), worst_month=100 * float(mo.min()), worst_day=100 * float(r.min()))
    q = [x for x in tr if a.value // 10**6 <= x[1] < b.value // 10**6]
    if q:
        R = np.array([x[3] for x in q]); w = np.array([x[2] for x in q]); w = np.where(np.isfinite(w), w, 1.); pn = w * R; o |= dict(trades_week=len(q) / (yrs * 365 / 7), win=100 * float((R > 0).mean()), pf=float(pn[pn > 0].sum() / -pn[pn < 0].sum()), avg=float(R.mean()), payoff=float(R[R > 0].mean() / -R[R < 0].mean()))
    return o


def report():
    U = lambda x: pd.Timestamp(x, tz="UTC"); rm = load("rmsc", "research/diagnostics/r2_decompose5/reset_metric.py").v388; hi = {k: pickle.loads((H / f"hist_{k}.pkl").read_bytes()) for k in range(4)}; un = pickle.loads((H / "unseen.pkl").read_bytes()); out = {}
    periods = [("5y", hi, *map(U, P[0][1:])), ("last", hi, *map(U, P[1][1:])), ("new75", un, U("2026-10-09"), U("2026-12-23"))]
    for nm, D, a, b in periods:
        g1 = b + pd.Timedelta(hours=3) if nm == "new75" else rm.Y1; t0 = a + pd.Timedelta(hours=4) if nm == "new75" else U("2021-09-24 04:00")
        for n in ("G2", "C2", "M5h", "M1"):
            c = [rm.hourly(D[k][n], t0, g1) for k in range(4)]; T = [D[k][n]["tr"] for k in range(4)]
            z = [stats(sum(x[0] for x in c) / 4, sum(x[1] for x in c) / 4, [y for t in T for y in t], a, b)] if n in ("G2", "C2") else [stats(*c[k], T[k], a, b) for k in range(4)]; out[(nm, n)] = {q: float(np.mean([x[q] for x in z])) for q in z[0]}
            if len(z) > 1: out[(nm, n)] |= {"dd_worst_clock": max(x["dd"] for x in z), "sharpe_min": min(x["sharpe"] for x in z)}
        px = pd.concat([pd.read_parquet(x, columns=["open_time", "close"]) for x in ([p for p in (ROOT / "data/raw/btc_intraday_20260924").glob("klines_1m_*.parquet") if p.stem[-4:] >= "2021"] if nm != "new75" else [ROOT / "data/raw/binance_klines_older/BTCUSDT_1m.parquet", ROOT / "data/raw/binance_klines_cache/BTCUSDT_1m.parquet"]) if x.exists()]); px["open_time"] = pd.to_datetime(px["open_time"], utc=True); s = px.drop_duplicates("open_time").set_index("open_time")["close"].sort_index().astype(float); h = s.resample("1h", label="right", closed="left").last().dropna(); l = s.resample("1h", label="right", closed="left").min().dropna(); out[(nm, "BTC hold")] = stats(h, l, [], a, b)
    T = pd.DataFrame(out).T; pd.set_option("display.width", 250); print(T.round(2).T.to_string()); T.to_json(H / "scorecard.json") if False else (H / "scorecard.json").write_text(json.dumps({f"{a}|{b}": v for (a, b), v in out.items()}, indent=1))


if __name__ == "__main__": history(int(sys.argv[2])) if sys.argv[1] == "history" else unseen() if sys.argv[1] == "unseen" else report()
