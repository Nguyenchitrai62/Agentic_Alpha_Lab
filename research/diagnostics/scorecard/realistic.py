"""The 75 unseen days made as close to a real Bybit account as the stored data allow. realistic.py <row> [start end] (one process per row; run onemodel/bybit_fetch.py first for newer candles). Frozen rules, nothing chosen.
Decisions stay on Binance data as live; fills, stops and equity use Bybit candles (rows BY*). Rows: BN = as reported so far; BY = Bybit prices; BYL = + every order 15 minutes late; BYLS = + stops fill at the worst half of their minute (stop_slip 0.5) and limits need a trade 2 bps beyond the price; BOT = BYLS with the bot's real delay (trend orders from minute 5)."""
import torch  # noqa: F401
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]; import prospective_g2 as pg
ROWS = {"BN": (False, {}), "BY": (True, {}), "BYL": (True, dict(win_start=15)), "BYLS": (True, dict(win_start=15, stop_slip=.5, fill_through_bps=2.)), "BOT": (True, dict(win_start=5, stop_slip=.5, fill_through_bps=2.))}
name = sys.argv[1]; bybit, extra = ROWS[name]; start, end = (pd.Timestamp(x, tz="UTC") for x in ([x for x in sys.argv[2:] if x[:2] == "20"] or ("2026-10-09", "2026-12-23"))); src = (ROOT / "research/diagnostics/oos_20261224/score.py").read_text(encoding="utf-8")
a = "eu.simulate(books, opens, prep, trade=trade, win_start=5, events=ev, **kw)"; assert src.count(a) == 1; src = src.replace(a, "eu.simulate(books, opens, prep, trade=trade, events=ev, **{**dict(win_start=5), **kw, **EXTRA})"); 
for a, b in (('kw.pop("sleeve_fill_size", None)', 'kw.pop("sleeve_fill_size", None); trade = dict(trade, book_mult=cfg.get("bm", 1.0))'),): assert src.count(a) == 1, a; src = src.replace(a, b)
sc = type(sys)("sc_real"); sc.__file__ = str(ROOT / "research/diagnostics/oos_20261224/score.py"); sc.EXTRA = extra; exec(compile(src, sc.__file__, "exec"), sc.__dict__); base = sc.scorer
def bb(s, a_, b_):
    d = pd.read_parquet(ROOT / f"data/raw/bybit_1m_oos_20261224/{s}_1m.parquet"); d["open_time"] = pd.to_datetime(d["open_time"], unit="ms", utc=True); return d.set_index("open_time").loc[a_:b_].astype(float)
def scorer(st):
    so = base(st); so.load_minutes = lambda e: {s: (bb if bybit else pg.candles)(s, st - pd.Timedelta(days=so.WARM_DAYS), e) for s in so.SYMS}; return so
sc.scorer = scorer; so = scorer(start); w, _ = pg.books(end, start); rows = {"G2": {"agents": True}, "BOOK": {"dip": 0.0}, "DIP": {"book": 0.0, "agents": True}} | ({k: {"agents": True, "bm": b, "kd": max(d, .01), "dip": 1.0 if d else 0.0} for k, (b, d) in {"HD": (1., .85), "BD2": (1.25, 1.275), "BD1": (1.5, .85), "T15": (1.5, 0.), "T20": (2., 0.)}.items()} if "splits" in sys.argv else {}) | ({"HDC": {"agents": True, "kd": .85, "feed": "c2"}, "K12": {"agents": True, "kd": 1.2}, "K12C": {"agents": True, "kd": 1.2, "feed": "c2"}, "HD": {"agents": True, "kd": .85}} if "combo" in sys.argv else {}); fd = {"c2": pg.c2_feed(start, end, so.SYMS)} if "combo" in sys.argv else {}
if "crash" in sys.argv: d = pd.read_parquet(ROOT / "artifacts/kaggle_crash/new/mult.parquet"); rows = {"G2": {"agents": True}, "K12C": {"agents": True, "kd": 1.2, "feed": "c2"}, "K12S": {"agents": True, "kd": 1.2, "feed": "c2", "crash": {(t, c, int(k), int(g)): m for t, c, k, g, m in zip(d["T"], d["sym"], d["clock"], d["rung"], d["mult"])}}}; rows |= {"G2C": {**rows["K12C"], "kd": 1.7}, "G2S": {**rows["K12S"], "kd": 1.7}}; fd = {"c2": pg.c2_feed(start, end, so.SYMS)}
ph = dict(sc.phase((k, start, end, w, fd, rows)) for k in range(4)); out = {}
for n in rows:
    e, mn = so.hourly_mix({str(k): ph[k][n] for k in range(4)}, start + pg.H4, end + pd.Timedelta(hours=3)); pk = np.maximum.accumulate(np.concatenate([[1.], e.to_numpy()]))[1:]; r = [x[-1] for k in ph for x in ph[k][n]["rungs"]]; q = [x[-1] for k in ph for x in ph[k][n]["book"]]; out[n] = dict(total=round(100 * float(e.iloc[-1] - 1), 2), dd=round(100 * float(np.max(1 - np.minimum(e, mn) / pk)), 2), dips=len(r), trend=len(q), dip_avg_bps=round(1e4 * float(np.mean(r)), 1) if r else None)
print(name, json.dumps(out)); (H / f"real_{name}.json").write_text(json.dumps({"start": str(start), "end": str(end), **out}))
