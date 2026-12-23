"""Prospective score of G2 (the deployed BOT rules) from 2026-12-24 on, independent of how long this machine was on.

Why: the paper bot only collects evidence while the PC runs, and the PC is switched off for hours or days every week. Models and rules are
frozen; the backend computes every missed member row AS OF its bar (only data up to that bar), and prices are public. So the same engine that
scored the unseen window 2026-10-09 .. 12-23 can score every bar from the start date, whether or not the machine was on. The paper bot is then
only the check of the execution, not the source of the evidence. A replay, not live fills: label it so.

Rules = research/diagnostics/oos_20261224/score.py (4 clocks, gate costs, fills from minute 5, stop first, adverse funding, bear rule).
The drawdown governor starts from 75 days of warm-up before the start date, as a real account that follows the plan.
  python scripts/prospective_g2.py                                       # 2026-12-24 .. last closed 4h bar -> prospective_g2.json
  python scripts/prospective_g2.py --start 2026-10-09 --end 2026-12-23 --no-save      # check: must give -8.13 % / DD 15.17 %
"""
import torch  # noqa: F401  (before pandas on this host)
import argparse
import importlib.util
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/raw/binance_klines_cache"
OUT = ROOT / "artifacts/research/advisor_shadow/prospective_g2.json"
START = pd.Timestamp("2026-12-24", tz="UTC")
H4 = pd.Timedelta(hours=4)
ROWS = {"G2": {}, "BOOK": {"dip": 0.0}, "DIP": {"book": 0.0}}


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def harness():
    """The out-of-sample scorer, reading the 1m candles of the shared store (older archives only when the warm-up needs them)."""
    sc = _load("score_oos_20261224", "research/diagnostics/oos_20261224/score.py")
    base = sc.scorer

    def scorer(start):
        so = base(start)
        archive = so.load_minutes

        def minutes(end):
            new = {}
            for s in so.SYMS:
                k = pd.read_parquet(CACHE / f"{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close"])
                new[s] = k.assign(open_time=pd.to_datetime(k.open_time, utc=True)).set_index("open_time").sort_index().astype(float)
            warm = start - pd.Timedelta(days=so.WARM_DAYS)
            if warm < max(d.index[0] for d in new.values()):
                old = archive(end)
                new = {s: pd.concat([old[s], d]) for s, d in new.items()}
            return {s: d[~d.index.duplicated(keep="last")].sort_index().loc[warm:] for s, d in new.items()}
        so.load_minutes = minutes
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


def _phase(args):
    return harness().phase(args)


def run(start, end, workers=2):
    from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached
    sc = harness()
    so = sc.scorer(start)
    for s in so.SYMS:
        fetch_klines_cached(s, "1m", (end - pd.Timedelta(days=1)).to_pydatetime(), end.to_pydatetime(), cache_dir=CACHE)
    w, bear = books(end, start)
    with ProcessPoolExecutor(workers) as ex:
        ph = dict(ex.map(_phase, [(k, start, end, w, {}, ROWS) for k in range(4)]))
    days = (end - start) / pd.Timedelta(days=1)
    out = dict(kind="replay of frozen rules on data after the freeze (not live fills)", start=str(start), end=str(end), days=round(days, 2),
               generated_at=pd.Timestamp.now(tz="UTC").isoformat(), bear_share=round(bear, 3), rows={})
    for n in ROWS:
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
