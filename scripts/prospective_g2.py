"""Prospective score of G2 (the deployed BOT rules) from 2026-12-24 on, independent of how long this machine was on.

Why: the paper bot only collects evidence while the PC runs, and the PC is switched off for hours or days every week. Models and rules are
frozen; the backend computes every missed member row AS OF its bar (only data up to that bar), and prices are public. So the same engine that
scored the unseen window 2026-10-09 .. 12-23 can score every bar from the start date, whether or not the machine was on. The paper bot is then
only the check of the execution, not the source of the evidence. A replay, not live fills: label it so.

Rules = research/diagnostics/oos_20261224/score.py (4 clocks, gate costs, fills from minute 5, stop first, adverse funding, bear rule).
The drawdown governor starts from 75 days of warm-up before the start date, as a real account that follows the plan.
  python scripts/prospective_g2.py                                       # 2026-12-24 .. last closed 4h bar -> prospective_g2.json
  python scripts/prospective_g2.py --start 2026-10-09 --end 2026-12-23 --no-save      # check: must give -7.67 % / DD 15.71 %
"""
try:
    import torch  # noqa: F401  (before pandas on this host; not needed on a server without it)
except ImportError:
    pass
import argparse
import importlib.util
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE, OLDER = ROOT / "data/raw/binance_klines_cache", ROOT / "data/raw/binance_klines_older"
MIN, MAX_HOLE = pd.Timedelta(minutes=1), pd.Timedelta(hours=2)
OUT = ROOT / "artifacts/research/advisor_shadow/prospective_g2.json"
START = pd.Timestamp("2026-12-24", tz="UTC")
H4 = pd.Timedelta(hours=4)
# agents = the frozen size / take-profit models of the dip bids, as in the deployed plan. Missing here until 2026-12-24 16:40 VN (no trade had been scored
# from the start date yet); with them the 75-day check gives -7.67 % / DD 15.71 % instead of -8.13 % / 15.17 %.
ROWS = {"G2": {"agents": True}, "BOOK": {"dip": 0.0}, "DIP": {"book": 0.0, "agents": True},
        # HD = G2 with half the dip size: the best trend / dip split tried there with a drawdown below 20 % when Bybit prices, late orders, harder fills and slipping
        # stops are all counted (research/diagnostics/realalloc, 2026-12-24). The low-risk candidate, scored next to G2, not a decision.
        "HD": {"agents": True, "kd": 0.85}}
# C2 = G2 with the frozen Chronos dip-size tilt: the only tilt that beat G2 beyond engine noise on the selection years AND the most recent year
# (research/diagnostics/g2noise, 2026-12-24). Scored next to G2; the go / stop decision stays on G2.
# K12C = dips x1.2 instead of x1.7, with the same tilt: under realistic Bybit execution 3.78 %/month with drawdown 16 % against G2's 4.04 / 23 %
# (research/diagnostics/realcombo, 2026-12-24). The leading candidate; the go / stop decision stays on G2.
C2_ROW = {"C2": {"feed": "c2", "agents": True}, "K12C": {"feed": "c2", "agents": True, "kd": 1.2}}
# K12S = K12C + the crash network: every dip size x0.5 / x1 / x1.5 from the minutes before the fill (research/diagnostics/rawnets, 2026-12-24). The first change
# that passed the selection years, the most recent year AND the 75 unseen days: 3.78 -> 4.08 (mean of two trainings), 3.65 -> 3.84 %/month, -5.8 -> -2.9 %. Leading candidate, bot only.
CRASH_DIR = ROOT / "artifacts/kaggle_crash/new"
C2_LIVE = ROOT / "artifacts/research/chronos_shadow/chronos_features_live.parquet"
C2_FILL = ROOT / "artifacts/research/chronos_shadow/chronos_features_backfill.parquet"


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def candles(sym, start, end):
    """1m candles start .. end from the shared store plus its older part. Raises on a hole: the engine would fill it silently and still
    print a score (a missing warm-up moved the 75-day result from -8.13 to -10.04 %, 2026-12-24)."""
    d = pd.concat([pd.read_parquet(p, columns=["open_time", "open", "high", "low", "close"])
                   for p in (OLDER / f"{sym}_1m.parquet", CACHE / f"{sym}_1m.parquet") if p.exists()])
    d = d.assign(open_time=pd.to_datetime(d.open_time, utc=True)).set_index("open_time").sort_index().astype(float)
    d = d[~d.index.duplicated(keep="last")].loc[start:]
    t = d.index[d.index < end]
    edges = t.insert(0, start - MIN).append(pd.DatetimeIndex([end]))
    hole = (edges[1:] - edges[:-1]).max()
    if hole > MAX_HOLE:
        raise RuntimeError(f"{sym}: {hole} of 1m candles missing between {start} and {end}, not scored")
    return d


def fetch(syms, start, end):
    """Bring the shared store up to `end`; what it lacks at the front goes to a separate store (the live plans read the shared one often)."""
    from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached as get

    def one(s):
        get(s, "1m", (end - pd.Timedelta(days=1)).to_pydatetime(), end.to_pydatetime(), cache_dir=CACHE)
        first = pd.to_datetime(pd.read_parquet(CACHE / f"{s}_1m.parquet", columns=["open_time"]).open_time, utc=True).min()
        if start < first:
            get(s, "1m", start.to_pydatetime(), (first - MIN).to_pydatetime(), cache_dir=OLDER)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, syms))


def harness():
    """The out-of-sample scorer, reading 1m candles from the public-price stores."""
    sc = _load("score_oos_20261224", "research/diagnostics/oos_20261224/score.py")
    base = sc.scorer

    def scorer(start):
        so = base(start)
        so.load_minutes = lambda end: {s: candles(s, start - pd.Timedelta(days=so.WARM_DAYS), end) for s in so.SYMS}
        return so
    sc.scorer = scorer
    return sc


def books(end, start):
    """0.8 O1 + 0.2 CB from the shadow log (prospective rows, else as-of backfill rows), long side halved in a BTC bear market."""
    from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached
    fw = _load("forward_v205_pg", "scripts/forward_v205.py")
    a, b = fw.live_books("v240_O1"), fw.live_books("v285_CB")
    bars = pd.date_range(start - pd.Timedelta(days=9), end - H4, freq="4h")
    miss = bars.difference(a.index.intersection(b.index))
    if len(miss):
        raise RuntimeError(f"{len(miss)} member rows missing, first {miss[0]}: let the backend finish its backfill first")
    w = 0.8 * a.loc[bars] + 0.2 * b.loc[bars]
    k = fetch_klines_cached("BTCUSDT", "4h", (bars[0] - 1300 * H4).to_pydatetime(), (end - H4).to_pydatetime(), cache_dir=CACHE)
    o = k.set_index("open_time")["open"].astype(float)
    bear = (o < o.rolling(1200, min_periods=1200).mean()).reindex(bars)
    w.loc[bear.to_numpy()] = w.loc[bear.to_numpy()].where(w.loc[bear.to_numpy()] <= 0, w.loc[bear.to_numpy()] * 0.5)
    return w, float(bear.mean())


def c2_feed(start, end, syms):
    """{(sym, clock, bar open): multiplier}: the live log first, bars the machine missed computed as of their open into a separate file."""
    def read():
        out = {}
        for p in (C2_FILL, C2_LIVE):
            if p.exists():
                d = pd.read_parquet(p, columns=["sym", "shift", "T", "c2_mult"])
                out.update({(s, int(h), pd.Timestamp(t)): float(m) for s, h, t, m in zip(d["sym"], d["shift"], pd.to_datetime(d["T"], utc=True), d["c2_mult"])})
        return out
    hours = pd.date_range(start, end - pd.Timedelta(hours=1), freq="h")
    lack = lambda f: [t for t in hours if any((s, t.hour % 4, t) not in f for s in syms)]
    f = read()
    miss = lack(f)
    if miss:
        n = int((miss[-1] - miss[0]) / pd.Timedelta(hours=1)) + 1
        r = subprocess.run([sys.executable, str(ROOT / "scripts/chronos_shadow.py"), "--once", "--backfill-hours", str(n), "--now",
                            (miss[-1] + pd.Timedelta(minutes=30)).isoformat(), "--out", str(C2_FILL)], cwd=str(ROOT), capture_output=True, text=True)
        f = read()
        miss = lack(f)
        if miss:
            print(f"C2 not scored: {len(miss)} hours without a Chronos row (exit {r.returncode}) {(r.stderr or r.stdout)[-300:]}", file=sys.stderr)
            return None
    return f


def crash_feed(end):
    """{(bar open, symbol, clock, rung): size factor} for every majors' fill up to `end`, built by the research code; None when it cannot be built."""
    tool = ROOT / "research/diagnostics/rawnets/newfills.py"
    for args in (["build", end.strftime("%Y-%m-%d %H:%M")], ["score"]):
        r = subprocess.run([sys.executable, "-W", "ignore", str(tool), *args], cwd=str(ROOT), capture_output=True, text=True)
        if r.returncode:
            print(f"K12S not scored: {args[0]} failed: {(r.stderr or r.stdout)[-300:]}", file=sys.stderr)
            return None
    d = pd.read_parquet(CRASH_DIR / "mult.parquet")
    return {(pd.Timestamp(t), s, int(c), int(k)): float(m) for t, s, c, k, m in zip(d["T"], d["sym"], d["clock"], d["rung"], d["mult"])}


def state_shares(start, end):
    """{(bar open, symbol): (long, short)} of the frozen market-state model, brought up to date first; None when it cannot be."""
    tool = [sys.executable, "-W", "ignore", str(ROOT / "scripts/state_shadow.py")]
    p = ROOT / "artifacts/research/state_shadow/shares.parquet"
    last = pd.Timestamp(int(pd.read_parquet(p, columns=["T"])["T"].max()) * 60, unit="s", tz="UTC") if p.exists() else start
    if last < end:
        for args in (["fetch"], ["run", str(min(last, start).tz_localize(None)), str(end.tz_localize(None))]):
            r = subprocess.run([*tool, *args], cwd=str(ROOT), capture_output=True, text=True)
            if r.returncode:
                print(f"K12SM not scored: state_shadow {args[0]} failed: {(r.stderr or r.stdout)[-300:]}", file=sys.stderr)
                return None
    d = pd.read_parquet(p)
    syms = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
    d = d[d["T"] >= int(start.timestamp()) // 60]
    return {(t, syms[c]): (x, y) for t, c, x, y in zip(pd.to_datetime(d["T"] * 60, unit="s", utc=True), d.coin, d.long, d.short)}


def _phase(args):
    return harness().phase(args)


def run(start, end, workers=1):  # one clock at a time: two ran out of memory on this PC
    sc = harness()
    so = sc.scorer(start)
    fetch(so.SYMS, start - pd.Timedelta(days=so.WARM_DAYS), end)
    w, bear = books(end, start)
    f = c2_feed(start, end, so.SYMS)
    rows = {**ROWS, **(C2_ROW if f else {})}
    crash = crash_feed(end) if f else None
    if crash is not None:
        rows["K12S"] = {**C2_ROW["K12C"], "crash": crash}
        rows["G2S"] = {**C2_ROW["C2"], "crash": crash}  # full dip size x1.7 with both networks: 4.65 %/month (mean of two trainings), drawdown 18 %, but -9.2 % in the 75 unseen days
        e2 = CRASH_DIR / "mult_e2.parquet"  # K12E: mean of both trainings of the crash network, moving cut points; passed every registered condition 2026-12-25
        if e2.exists():
            d2 = pd.read_parquet(e2)
            rows["K12E"] = {**C2_ROW["K12C"], "crash": {(pd.Timestamp(t), s, int(c), int(k)): float(m) for t, s, c, k, m in zip(d2["T"], d2["sym"], d2["clock"], d2["rung"], d2["mult"])}}
        rows["K12SF"] = {**rows["K12S"], "free": True}  # K12S whose trend size follows the forecast at once: +0.36 %/month 2021-2025, +0.39 in the last year, but -2.0 points in the 75 unseen days: score only
        rows["K12SL"] = {**rows["K12S"], "loose": True}  # stop never moved to the entry and 6 instead of 4 daily sigma away: +0.23 %/month on 35 other coins (t 3.7) but only 3 of 5 years: score only
        rows["K12S6"] = {**rows["K12S"], "dip_sl": 6.0}  # dip stop at 6 instead of 4 sigma: better in every year on 72 other coins, +0.10 / +0.02 %/month here, but -0.5 points in the 75 unseen days: score only
        st = state_shares(start, end)
        if st:
            rows["K12SM"] = {**rows["K12S"], "free": True, "state": st}  # K12SF whose trend size is set by the market-state model: score only
    with ProcessPoolExecutor(workers) as ex:
        ph = dict(ex.map(_phase, [(k, start, end, w, {"c2": f or {}}, rows) for k in range(4)]))
    days = (end - start) / pd.Timedelta(days=1)
    out = dict(kind="replay of frozen rules on data after the freeze (not live fills)", start=str(start), end=str(end), days=round(days, 2),
               generated_at=pd.Timestamp.now(tz="UTC").isoformat(), bear_share=round(bear, 3), rows={})
    for n in rows:
        e, mn = so.hourly_mix({str(s): ph[s][n] for s in range(4)}, start + H4, end + pd.Timedelta(hours=3))
        peak = np.maximum.accumulate(np.concatenate([[1.0], e.to_numpy()]))[1:]
        r, b = ([x[-1] for s in ph.values() for x in s[n][key]] for key in ("rungs", "book"))
        out["rows"][n] = dict(total_pct=round(100 * float(e.iloc[-1] - 1), 2), dd_pct=round(100 * float(np.max(1 - np.minimum(e, mn) / peak)), 2),
                              dips=len(r), books=len(b), win_pct=round(100 * float(np.mean(np.array(r + b) > 0)), 1) if r + b else None)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default=str(START))
    ap.add_argument("--end", default=None)
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args(argv)
    utc = lambda x: pd.Timestamp(x) if pd.Timestamp(x).tzinfo else pd.Timestamp(x, tz="UTC")
    start, end = utc(a.start), utc(a.end) if a.end else pd.Timestamp.now(tz="UTC").floor("4h")
    if end <= start:
        print(f"starts {start}: nothing to score yet")
        return 0
    res = run(start, end)
    print(json.dumps(res, indent=1))
    if not a.no_save:
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, indent=1))
        tmp.replace(OUT)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
    raise SystemExit(main())
