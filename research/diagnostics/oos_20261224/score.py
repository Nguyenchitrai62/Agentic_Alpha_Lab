"""Replay the frozen rules on 2026-10-09 .. 2026-12-23 (see PLAN.md).  score.py check | run"""
try:
    import torch  # noqa: F401
except ImportError:  # a server without torch: only the DLL load order on the research PC needs it
    pass
import importlib.util, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[3]; HERE = Path(__file__).parent
H4 = pd.Timedelta(hours=4)
WARM = pd.Timestamp("2026-07-10", tz="UTC")
ROWS = {"G2": {}, "BOOK": {"dip": 0.0}, "DIP": {"book": 0.0}, "C2": {"feed": "c2"}, "K2": {"feed": "k2"}, "B7": {"feed": "b7"},
        "B7C2": {"feed": "b7c2"}, "X13": {"const": 1.3}}


def with_share(eu):
    """engine_user.simulate that multiplies the wanted trend position by trade["share"](i, a), if given, after the signal threshold."""
    import inspect
    if hasattr(eu, "_shared"):
        return
    src, a = inspect.getsource(eu.simulate), 'tg = tg * P.get("book_mult", 1.0)'
    assert src.count(a) == 1
    ns = dict(eu.__dict__)
    exec(compile(src.replace(a, a + ' * (P["share"](i, a) if "share" in P else 1.0)'), "engine_share", "exec"), ns)
    eu.simulate, eu._shared = ns["simulate"], True


def follow(old, band=0.2, share=None):
    """The trend position follows the wanted size: any gap above 20 %, no pause of a day (research/diagnostics/trader, row F20)."""
    def pol(i, a, st):
        if share is not None and share(i, a) == 0:
            return "wait" if st["pos"] == 0 else "close" if "close" in st["valid"] else "hold"
        if st["pos"] == 0 or st["sgn"] != st["pos"]:
            return old(i, a, st)
        want, w = abs(st["tg"]), st["w"]
        if want - w > band * want and "add" in st["valid"]:
            return {"add": want - w}
        if w - want > band * want and "reduce" in st["valid"]:
            return {"reduce": min(1.0, 1 - want / w)}
        return "hold"
    return pol


def _load(n, p):
    s = importlib.util.spec_from_file_location(n, str(p)); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def scorer(start):
    so = _load("score_oos", ROOT / "research/diagnostics/oc_bookoos/score_oos.py")
    so.OOS_DIR, so.OOS_START = ROOT / "data/raw/majors_1m_oos_20261224", start
    return so


def std(rec, syms):
    sc = float(rec.get("portfolio_scale") or 1.0)
    return {s: (float(rec["perp_weight"].get(s, 0.0)) + float(rec["spot_weight"].get(s, 0.0))) / (0.8 * sc) for s in syms}


def replay_books(syms):
    f = {}
    for c in ("v240_O1", "v285_CB"):
        rec = [json.loads(x) for p in sorted(HERE.glob(f"members_{c}_*.jsonl")) for x in p.read_text().splitlines()]
        f[c] = pd.DataFrame({pd.Timestamp(r["decision_bar_close"]) + pd.Timedelta(milliseconds=1) - H4: std(r, syms) for r in rec}).T.sort_index()
    idx = f["v240_O1"].index.intersection(f["v285_CB"].index)
    grid = pd.date_range(idx.min(), idx.max(), freq="4h")
    assert len(grid.difference(idx)) == 0, f"missing member rows: {grid.difference(idx)[:5]}"
    return 0.8 * f["v240_O1"].loc[idx] + 0.2 * f["v285_CB"].loc[idx]


def bear_flags():
    """v421 rule on the 4h BTC open grid; 1200 bars of public klines before the window."""
    sys.path.insert(0, str(ROOT / "src"))
    from agentic_alpha_lab.data.binance_usdm import fetch_klines
    k = fetch_klines("BTCUSDT", "4h", pd.Timestamp("2026-02-01", tz="UTC").to_pydatetime(), pd.Timestamp("2026-12-23", tz="UTC").to_pydatetime())
    o = k.set_index("open_time")["open"].astype(float)
    return o < o.rolling(1200, min_periods=600).mean()


def feeds():
    out = {}
    for n in ("c2", "k2", "b7"):
        p = HERE / f"feeds/{n}.parquet"
        if not p.exists(): continue
        d = pd.read_parquet(p)
        out[n] = {(s, int(h), pd.Timestamp(t)): float(m) for s, h, t, m in zip(d["sym"], d["shift"], d["T"], d["k2_mult"])}
    cs = _load("cascade_shadow", ROOT / "scripts/cascade_shadow.py")
    out["b7c2"] = {k: cs.stack_mult(v, out["c2"].get(k, 1.0)) for k, v in out["b7"].items()}
    return out


def agent_hooks(shift, idx, cols, live0, M):
    """Size and take-profit of every dip bid from the frozen v321 agents, as the deployed plan (added 2026-12-24: the first replays left them out).
    State = shifted bar opens (200 days of 1h klines) + 1m candles; bars before the window get 1.0."""
    sys.path.insert(0, str(ROOT / "src"))
    from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached
    fp, ft = _load(f"ftp{shift}", ROOT / "scripts/forward_trade_phase.py"), _load(f"ft{shift}", ROOT / "scripts/forward_trade.py")
    end = max(m.index[-1] for m in M.values()) + pd.Timedelta(minutes=1); k1h = {}
    for s in fp.SYMS:
        h = fetch_klines_cached(s, "1h", (live0 - fp.OPEN_HISTORY).to_pydatetime(), end.to_pydatetime(), cache_dir=ROOT / "data/raw/binance_klines_cache")
        h["open_time"] = pd.to_datetime(h["open_time"], utc=True)
        k1h[s] = h.drop_duplicates("open_time").set_index("open_time")[["open"]].astype(float)
    k1 = {s: M[s][M[s].index >= live0 - fp.K1_HISTORY][["open", "high", "low", "close"]].astype(float) for s in fp.SYMS}
    opens, _ = fp.merge_opens(fp.opens_from_hours(k1h, shift), fp.opens_from_minutes(k1, shift))
    opens = opens[opens.index < end]
    size, tp, _ = ft.g2_hooks(idx, fp.phase_floor(end - pd.Timedelta(minutes=1), shift), live0, end, "v321_r2_dip_agents", market=(opens, k1))
    pos = {a: list(fp.SYMS).index(c) for a, c in enumerate(cols)}
    return lambda i, a, r, f: size(i, pos[a], r, f), lambda i, a, r, f: tp(i, pos[a], r, f)


def phase(args):
    shift, start, end, books0, fd, rows = args
    so = scorer(start); syms = so.SYMS
    sys.path.insert(0, str(ROOT / "research/diagnostics/phase_offset_full"))
    import phase_offset_full as pof
    M = {k: v[v.index < end] for k, v in so.load_minutes(end).items()}; res = {}  # nothing after the window end, as the reference
    live0, live1 = start + pd.Timedelta(hours=shift), end + pd.Timedelta(hours=shift)
    hist = pof._load(f"h{shift}", ROOT / "backend/history_tm.py"); v221 = pof._load(f"v{shift}", pof.RD / "v221/v221_grid_hysteresis.py")
    eu, v216 = v221.eu, v221.v216; cap = {}
    eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(
        idx=idx, eq=eq.copy(), eq_min=eq_min.copy(), eq_max=(eq if eq_max is None else eq_max).copy()) or {}
    eu.v110.START, eu.v110.END = live0, live1
    w0 = start - pd.Timedelta(days=so.WARM_DAYS)
    grid = pd.date_range(w0.floor("4h") + pd.Timedelta(hours=shift), live1 + H4, freq="4h")
    opens, prep = pof.prep_idx(M, grid, shift, syms)
    idx, cols = prep["idx"], list(prep["cols"]); O, C, sg = prep["O"], prep["C"], prep["sig4"]
    hooks = agent_hooks(shift, idx, cols, live0, M) if any(c.get("agents") for c in rows.values()) else None
    for name, cfg in rows.items():
        books = cfg.get("books", books0).reindex(idx, method="ffill").fillna(0.0)[cols] * cfg.get("book", 1.0)
        kw, trade = pof.pipe_setup("v321", hist, v221, v216, idx, cols, False)
        if cfg.get("free"): trade = dict(trade, policy=follow(trade["policy"]))
        if cfg.get("dip_sl"): kw["m_sleeve_sl"], kw["sleeve_budget_sl"] = cfg["dip_sl"], 4.0  # research/diagnostics/dips_alts
        if cfg.get("loose"): trade = dict(trade, be_k=None); kw["m_sl"], kw["m_tp"] = 6.0, 8.0  # research/diagnostics/rules_alts, LO
        if cfg.get("state"):  # market_state: {(bar open, symbol): (share of a long, share of a short)}
            with_share(eu); tab, bk = cfg["state"], books.to_numpy()

            def share(i, a, tab=tab, bk=bk):
                v = tab.get((idx[i] + H4, cols[a]))
                v = 1.0 if v is None else v[0] if bk[i, a] >= 0 else v[1]
                return v if v >= 0.1 else 0.0
            trade = dict(trade, share=share, policy=follow(trade["policy"], share=share))
        kw.pop("sleeve_fill_size", None)
        dip, kd = cfg.get("dip", 1.0), cfg.get("kd", 1.7)
        ag = hooks[0] if cfg.get("agents") else (lambda i, a, r, f: 1.0)
        if cfg.get("agents"): kw["sleeve_tp"] = hooks[1]
        sq = cfg.get("square")  # g2conf BD rows: agent size squared x a constant fixed before the window
        kw["sleeve_risk_budget"] = kw.get("sleeve_risk_budget", 0.26) * kd; kw["risk_mult"] = lambda i, e: 1.0; kw["sleeve_gross_cap"] = 2.0
        fm = fd.get(cfg.get("feed"), {}); const = cfg.get("const", 1.0); miss = set()

        def size(i, a, r, f):
            m, n = f - 1, 0
            for b in range(len(cols)):
                if b != a and np.isfinite(O[i, 0, b]) and np.isfinite(C[i, m, b]) and np.isfinite(sg[i][b]):
                    n += float(C[i, m, b]) <= float(O[i, 0, b]) * (1 - 2.5 * float(sg[i][b]))
            k = (cols[a], shift, idx[i] + H4)
            if fm and k not in fm and idx[i] + H4 >= live0: miss.add(k)
            z = ag(i, a, r, f)
            if "crash" in cfg: z *= cfg["crash"].get((idx[i] + H4, cols[a], shift, r), 1.0)  # rawnets: x0.5 / x1 / x1.5 decided on data up to the minute before the fill
            if sq: z = z * z * sq
            return z * dip * (1.0 / (1 + n)) * kd * const * fm.get(k, 1.0)

        kw["sleeve_fill_size"] = size; ev = []
        eu.simulate(books, opens, prep, trade=trade, win_start=5, events=ev, **kw)
        lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1)); i0 = int(np.argmax(lv)); base = cap["eq"][i0 - 1] if i0 else 1.0
        inwin = lambda t: pd.Timestamp(t) >= live0
        res[name] = {"t": [str(x) for x in cap["idx"][lv] + 2 * H4], "eq": (cap["eq"][lv] / base).tolist(),
                     "eq_min": (cap["eq_min"][lv] / base).tolist(), "eq_max": (cap["eq_max"][lv] / base).tolist(), "miss": len(miss),
                     "rungs": [(str(e["t"]), e["kind"], float(e["ret"])) for e in ev if e.get("kind") in ("rung_tp", "rung_sl", "rung_timeout")
                               and "ret" in e and inwin(e["t"]) and dip > 0],
                     "book": [(str(t), r) for t, r in so.book_episodes(ev) if inwin(t)]}
    return shift, res


def summarise(so, ph, name, start, end, draws=None):
    e, mn = so.hourly_mix({str(s): ph[s][name] for s in range(4)}, start + H4, end + pd.Timedelta(hours=3))
    pk = np.maximum.accumulate(np.concatenate([[1.0], e.to_numpy()]))[1:]
    tot = float(e.iloc[-1] - 1); days = (end - start).days
    r = [x[-1] for s in ph.values() for x in s[name]["rungs"]]; b = [x[-1] for s in ph.values() for x in s[name]["book"]]
    w = lambda z: round(100 * float(np.mean(np.array(z) > 0)), 1) if z else None
    kinds = pd.Series([x[1] for s in ph.values() for x in s[name]["rungs"]], dtype=object).value_counts().to_dict()
    mon = e.resample("MS").last(); mon = (mon / mon.shift(1).fillna(1.0) - 1).mul(100).round(2)
    out = dict(total=round(100 * tot, 2), monthly=round(100 * ((1 + tot) ** (365 / 12 / days) - 1), 2), dd=round(100 * float(np.max(1 - np.minimum(e, mn) / pk)), 2),
               rungs=len(r), rung_win=w(r), exits=kinds, book=len(b), book_win=w(b), all_win=w(r + b), months={str(k)[:7]: v for k, v in mon.items()},
               per_clock=[round(100 * (ph[s][name]["eq"][-1] - 1), 2) for s in range(4)], miss=sum(ph[s][name]["miss"] for s in range(4)))
    if draws is not None: out["pctile"] = round(100 * float(np.mean(draws <= tot)), 1)
    return out, e


def band(so, n):
    import pickle
    v388 = _load("v388", so.RD / "v388/v388_bot_stop_distance.py")
    e, _ = v388.mix(pickle.loads((so.RD / "v421/v421_runs.pkl").read_bytes()), "R2B1D17BFG2", v388.Y1 + pd.Timedelta(hours=12))
    r = np.log1p(e.resample("1D").last().pct_change().dropna().to_numpy()); c = np.concatenate([[0], np.cumsum(r)])
    return np.expm1(c[n:] - c[:-n])  # every overlapping n-day window


if __name__ == "__main__":
    t0 = time.time(); mode = sys.argv[1]
    if mode == "check":
        s, e = pd.Timestamp("2026-09-30", tz="UTC"), pd.Timestamp("2026-10-07", tz="UTC")
        so = scorer(s); so.oos_end = lambda: e; books, info = so.load_prospective_books()
        books = books[books.index < e + H4]; rows, fd = {"G2": {}}, {}
        jobs = [(s, e, rows)]
    else:
        so = scorer(pd.Timestamp("2026-10-09", tz="UTC")); books = replay_books(so.SYMS); bf = bear_flags().reindex(books.index)
        assert bf.notna().all(); b = bf.astype(bool).to_numpy(); books.loc[b] = books.loc[b].where(books.loc[b] <= 0, books.loc[b] * 0.5)
        print("bear filter binds on", round(100 * b.mean(), 1), "% of bars"); fd = feeds()
        end = pd.Timestamp("2026-12-23", tz="UTC"); ROWS = {k: v for k, v in ROWS.items() if v.get("feed") in (None, *fd)}
        jobs = [(pd.Timestamp("2026-10-09", tz="UTC"), end, ROWS), (pd.Timestamp("2026-09-30", tz="UTC"), end, {"G2": {}})]
    allres = {}
    with ProcessPoolExecutor(4) as ex:
        for s, e, rows in jobs:
            ph = dict(ex.map(phase, [(k, s, e, books, fd, rows) for k in range(4)])); dr = band(so, (e - s).days)
            out = {}
            for n in rows:
                out[n], eq = summarise(so, ph, n, s, e, dr)
                eq.to_frame("eq").to_parquet(HERE / f"eq_{mode}_{s.date()}_{n}.parquet"); print(s.date(), n, json.dumps(out[n]), flush=True)
            q = np.percentile(100 * dr, [5, 25, 50, 75, 95]).round(2).tolist(); print("band p5/25/50/75/95", q)
            allres[str(s.date())] = {"rows": out, "band": q}
    (HERE / f"results_{mode}.json").write_text(json.dumps(allres, indent=1)); print(f"{time.time() - t0:.0f}s")
