"""PLAN.md. run.py run <first group> <last group> | score"""
import gc, pickle, re, sys, time
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parent; U = lambda x: pd.Timestamp(x, tz="UTC"); H4 = pd.Timedelta(hours=4); A0, CUT, END = U("2021-01-01"), U("2025-09-24"), U("2026-09-20"); MAJ = {"BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"}
def coins():
    z = np.load(R / "artifacts/kaggle_trader2/data/bars.npz"); n = [str(x) for x in z["names"]]; lim = lambda x: int(U(x).timestamp()) // 60; ok = []
    for i, s in enumerate(n):
        t = z["T"][z["coin"] == i]
        if s not in MAJ and len(t) and t.min() <= lim("2020-12-20") and t.max() >= lim("2026-09-20"): ok.append(s)
    ok = sorted(ok); return [ok[i:i + 5] for i in range(0, len(ok) - 4, 5)]
VAR = ("R0", "F20", "BE", "SL6", "TP0", "K0", "GV", "K50", "K75", "LO")
def follow(old, band=.2):
    def pol(i, a, st):
        if st["pos"] == 0 or st["sgn"] != st["pos"]: return old(i, a, st)
        want, w = abs(st["tg"]), st["w"]
        if want - w > band * want and "add" in st["valid"]: return {"add": want - w}
        if w - want > band * want and "reduce" in st["valid"]: return {"reduce": min(1., 1 - want / w)}
        return "hold"
    return pol
def run(g0, g1):
    src = (R / "research/diagnostics/rawnets/data_crash.py").read_text(encoding="utf-8"); ns = {"__file__": str(R / "research/diagnostics/rawnets/data_crash.py")}; exec(compile(src[:src.index("def steps(m)")], "loader", "exec"), ns); load = ns["load"]
    sys.path.insert(0, str(R / "research/diagnostics/phase_offset_full")); import phase_offset_full as pof
    te = pd.read_parquet(R / "artifacts/trader_teacher.parquet"); te["t"] = pd.to_datetime(te.t, utc=True).astype("datetime64[ns, UTC]"); b = load("BTCUSDT")["open"].resample("4h").first(); bear = b < b.rolling(1200, min_periods=600).mean(); P = H / "runs.pkl"; res = pickle.loads(P.read_bytes()) if P.exists() else {}; G = coins(); print(len(G), "groups of 5", flush=True)
    for gi in range(g0, min(g1 + 1, len(G))):
        if (gi, 2) in res and all(v in res[(gi, 2)] for v in VAR): continue
        t0 = time.time(); syms = G[gi]; M = {s: load(s)[["open", "high", "low", "close"]] for s in syms}; M = {s: v[v.index >= U("2020-09-01")] for s, v in M.items()}
        # weights on the standard grid: row t = bar whose close makes the forecast known, used from t + 4 h on
        o4 = pd.DataFrame({s: v["open"].resample("4h").first() for s, v in M.items()}); vol = np.log(o4.shift(-1) / o4).rolling(42, min_periods=30).std() * 2190 ** .5  # up to the close of bar t = open of t + 4 h
        sg = te[te.sym.isin(syms)].pivot(index="t", columns="sym", values="signal").reindex(columns=syms); W = (sg / vol.reindex(sg.index)).replace([np.inf, -np.inf], np.nan).fillna(0.); gr = W.abs().sum(axis=1); W = W.div(gr.where(gr > 0, 1.), axis=0).mul((W.ne(0).sum(axis=1) / 5).clip(upper=1.), axis=0); W[W.index.hour != 0] = np.nan; W = W.ffill().fillna(0.); lo = bear.reindex(W.index).to_numpy(bool); W[lo] = W[lo].where(W[lo] <= 0, W[lo] * .5)
        for sh in (0, 2):
            hist = pof._load(f"h{gi}_{sh}", R / "backend/history_tm.py"); v221 = pof._load(f"v{gi}_{sh}", pof.RD / "v221/v221_grid_hysteresis.py"); eu, v216 = v221.eu, v221.v216; cap = {}; eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(idx=idx, eq=eq.copy(), mn=eq_min.copy()) or {}
            eu.v110.START, eu.v110.END = A0, END; grid = pd.date_range(U("2020-10-01") + pd.Timedelta(hours=sh), END, freq="4h"); opens, prep = pof.prep_idx(M, grid, sh, syms); idx, cols = prep["idx"], list(prep["cols"]); bk = W.reindex(idx, method="ffill").fillna(0.)[cols]; out = res.get((gi, sh), {})
            for v in VAR:
                if v in out: continue
                kw, trade = pof.pipe_setup("v321", hist, v221, v216, idx, cols, False); [kw.pop(k, None) for k in ("sleeve_fill_size", "sleeve_tp")]; kw["sleeve"] = False; ev = []
                if v == "F20": trade = dict(trade, policy=follow(trade["policy"]))
                if v == "BE": trade = dict(trade, be_k=None)
                if v == "SL6": kw["m_sl"], kw["m_tp"] = 6., 8.
                if v == "TP0": kw["m_tp"] = 1e3
                if v == "K0": trade = dict(trade, k_off=0.)
                if v in ("K50", "K75"): trade = dict(trade, n_valid=3, k_off={"K50": .5, "K75": .75}[v]); gp = trade["policy"]; kk = trade.pop("k_off"); trade["k_off"] = .25; trade["policy"] = lambda i, a, st, gp=gp, kk=kk: {"open": kk} if st["pos"] == 0 else gp(i, a, st)
                if v == "LO": trade = dict(trade, be_k=None); kw["m_sl"], kw["m_tp"] = 6., 8.
                if v == "GV": kw["gov"] = (9., 1.)
                eu.simulate(bk, opens, prep, trade=trade, win_start=5, stop_slip=.5, fill_through_bps=2., events=ev, **kw); q = pd.Series([e["kind"] for e in ev]).value_counts().to_dict(); out[v] = dict(t=cap["idx"] + 2 * H4, eq=cap["eq"].astype("float64"), mn=cap["mn"].astype("float64"), ev={k: int(x) for k, x in q.items() if k.startswith("book")})
            res[(gi, sh)] = out; del opens, prep; gc.collect()
        P.write_bytes(pickle.dumps(res)); print(gi, syms, {v: round(float(out[v]["eq"][-1]), 2) for v in VAR}, f"{time.time() - t0:.0f}s", flush=True); del M; gc.collect()
def score():
    res = pickle.loads((H / "runs.pkl").read_bytes()); Y = range(2021, 2026); X = {}
    for v in VAR:
        for k, r in res.items(): e = pd.Series(r[v]["eq"], r[v]["t"]); X[(v, *k)] = np.log(e).resample("MS").last().diff().where(lambda x: x.index >= A0).fillna(np.log(e).resample("MS").last())[lambda x: x.index >= A0]
    D = pd.DataFrame(X); print(len(res), "accounts,", len({k[0] for k in res}), "groups")
    def dd(v, a, b): z = []; [z.append(100 * float((1 - m / pk).max())) for k, r in res.items() for e, m in [(pd.Series(r[v]["eq"], r[v]["t"])[a:b], pd.Series(r[v]["mn"], r[v]["t"])[a:b])] for pk in [np.maximum.accumulate(e)]]; return np.mean(z)
    for v in VAR:
        m = 100 * D[v].mean(axis=1); d = 100 * (D[v] - D["R0"]).mean(axis=1); s, c = d[d.index < U("2025-09-01")], d[d.index >= U("2025-10-01")]; t = s.mean() / s.std() * len(s) ** .5 if v != "R0" else 0.; y = s.groupby(s.index.year).mean(); o = {k: sum(r[v]["ev"].get(k, 0) for r in res.values()) // len(res) for k in ("book_fill", "book_add", "book_reduce", "book_close", "book_stop", "book_tp")}; yd = np.mean([dd(v, U(f"{y_}-01-01"), U(f"{y_ + 1}-01-01")) for y_ in Y])
        print(f"{v:4s} %/month {m[m.index < U('2025-09-01')].mean():+.3f}, last year {m[m.index >= U('2025-10-01')].mean():+.3f} | gain {s.mean():+.3f} t {t:+.1f} by year {y.round(2).tolist()} confirming year {c.mean():+.3f} (t {c.mean() / c.std() * len(c) ** .5 if v != 'R0' else 0:+.1f}) | groups better {np.mean([(D[v][k] - D['R0'][k])[D.index < U('2025-09-01')].mean() > 0 for k in D['R0'].columns]):.0%} | yearly DD {yd:.1f} | orders {o}")
if __name__ == "__main__": run(int(sys.argv[2]), int(sys.argv[3])) if sys.argv[1] == "run" else score()
