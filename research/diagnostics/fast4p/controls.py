"""v421: dip GROSS-notional cap on the deployment pick R2B1D17BF (registry v421) - a deployment-safety version.

Why: OpenCode oc_kpi (research/tournament/oc_kpi/REPORT.md) measured R2B1D17BF's exposure: the dip risk budget (0.26 x 1.7, stop distance +
2 % gap per rung) admits up to ~6.4x equity of dip notional in calm markets (low sigma -> tight stops -> large rungs; max combined gross 6.40,
2025-08-14, shift 3). A price gap through those stops (exchange outage, flash crash beyond the 8-sigma backstop) is a tail risk the 5-year
history may understate. A hard notional cap limits that tail. Expected: lower return in calm years, DD about unchanged (history has no such
gap), so this is a SAFETY decision, judged on the cost in %/month.
Rule (fixed): engine hook sleeve_gross_cap G (new, default None = unchanged): a new dip rung is cut to the room left under G (sum of
notional / equity of the rungs still open at the fill minute, per phase sub-account) and skipped when no room is left.
Rows (fixed before running): R2B1D17BF (reference = v411 cache), R2B1D17BFG3 (G = 3.0), R2B1D17BFG2 (G = 2.0). Pool(2). Harness, reset
metric, full-path DD, robust selection and folds exactly as v411/v421. Fixed before running.

  python research/parallel/rounds/parallel-20260906-r2/v421/v421_gross_cap.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pickle
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RD = HERE.parents[2] / "research/parallel/rounds/parallel-20260906-r2"
ROOT = HERE.parents[2]
TABLES = RD / "v376" / "tables_hidden"
_G = dict(rule="inv", k=1.0, kd=1.7, bear=True, G=2.0)
ALL = {"X21": dict(_G, kd=2.1), "L3": dict(_G, slow=0.5, kd=2.1, lag=3), "L5": dict(_G, slow=0.5, kd=2.1, lag=5), "P1": dict(_G, kd=2.1, rnd=1), "P2": dict(_G, kd=2.1, rnd=2), "P3": dict(_G, kd=2.1, rnd=3)}
RUNS = {k: ALL[k] for k in sys.argv[1].split(",")} if len(sys.argv) > 1 else {}
TAG = "_".join(RUNS)
REF = "G2"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v388 = _load("v388_for_421", RD / "v388" / "v388_bot_stop_distance.py")
rm = _load("reset_for_421", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py")
Y1 = v388.Y1


def worker(shift):
    sys.path.insert(0, str(ROOT / "research/diagnostics/phase_offset_full"))
    import phase_offset_full as pof
    pod = pof._load(f"pod421_{shift}", ROOT / "research/diagnostics/phase_offset_dips/phase_offset_dips.py")
    hist = pof._load(f"hist421_{shift}", ROOT / "backend/history_tm.py")
    v221 = pof._load(f"v221_421_{shift}", pof.RD / "v221/v221_grid_hysteresis.py")
    fw = pof._load(f"fw421_{shift}", ROOT / "scripts/forward_v205.py")
    eu, v216 = v221.eu, v221.v216
    cap = {}
    eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(idx=idx, eq=eq.copy(), eq_min=eq_min.copy()) or {}
    sh = pd.Timedelta(hours=shift)
    live0, live1 = pof.DEV0 + sh, Y1 + sh
    eu.v110.START, eu.v110.END = live0, live1
    books154, _opens_std = eu.er.v154_books()
    M = pod.minutes()
    opens, prep = pof.prep_idx(M, books154.index + sh, shift, list(books154.columns))
    del M
    idx, cols = prep["idx"], list(prep["cols"])
    std_books = fw.research_books_d2(eu).reindex(books154.index).fillna(0.0)[cols]
    books = std_books.reindex(idx, method="ffill").fillna(0.0)
    btc = _opens_std["BTCUSDT"].reindex(books154.index)
    bear = (btc < btc.rolling(1200, min_periods=600).mean()).to_numpy()
    sb = std_books.copy()
    sb.loc[bear] = sb.loc[bear].where(sb.loc[bear] <= 0, sb.loc[bear] * 0.5)
    books_bear = sb.reindex(idx, method="ffill").fillna(0.0)
    hist.R2_TABLE = TABLES / f"r2_table_s{shift}.parquet"
    out = {}
    for name, cfg in RUNS.items():
        kw, trade = pof.pipe_setup("v321", hist, v221, v216, idx, cols, True)
        O, C, sg = prep["O"], prep["C"], prep["sig4"]
        base_size, rule = kw["sleeve_fill_size"], cfg["rule"]

        kd = cfg.get("kd", 1.0)

        ev, stops, ptr, miss = [], {}, [0], [0]
        eu.RUNGS_USED = list(kw.get("rungs", eu.RUNGS))
        cool = cfg.get("cool", False)
        COOL = pd.Timedelta(hours=24)

        def cooled(i, a):
            while ptr[0] < len(ev):  # index stop exits recorded so far (rungs of earlier bars and of this bar's earlier fills)
                e = ev[ptr[0]]
                ptr[0] += 1
                if e["kind"] == "rung_sl":
                    stops.setdefault(e["symbol"], []).append(e["t"])
            B = idx[i] + pd.Timedelta(hours=4)
            return any(s_ < B <= s_ + COOL for s_ in stops.get(cols[a], [])[-20:])

        def corr_size(i, a, r, f, base_size=base_size, rule=rule, kd=kd, cool=cool, nosleeve=cfg.get("sleeve") is False, slow=cfg.get("slow"), lag=cfg.get("lag", 2), rnd=cfg.get("rnd")):
            if rnd and np.random.default_rng([rnd, shift, i, a, r]).random() < 0.40:
                miss[0] += 1
                return 0.0
            if nosleeve:
                return 0.0
            if cool and cooled(i, a):
                return 0.0
            if slow is not None:
                op, sig = float(O[i, 0, a]), float(sg[i][a])
                lv, seen = op * (1 - eu.RUNGS_USED[r] * sig), float(C[i, max(f - lag, 0), a])
                if np.isfinite(seen) and seen <= lv * (1 + slow * sig):
                    miss[0] += 1
                    return 0.0
            m = f - 1
            n = 0
            for b in range(len(cols)):
                if b == a or not (np.isfinite(O[i, 0, b]) and np.isfinite(C[i, m, b]) and np.isfinite(sg[i][b])):
                    continue
                n += float(C[i, m, b]) <= float(O[i, 0, b]) * (1 - 2.5 * float(sg[i][b]))
            mult = 1.0 / (1 + n) if rule == "inv" else (0.5 if n >= 2 else 1.0)
            return mult * kd * base_size(i, a, r, f)
        kw["sleeve_fill_size"] = corr_size
        k = cfg["k"]
        kw["risk_mult"] = lambda i, e, k=k: k
        kw["sleeve_risk_budget"] = kw.get("sleeve_risk_budget", 0.26) * k * kd
        if "align" in cfg:
            kw["align"] = cfg["align"]
        if "G" in cfg:
            kw["sleeve_gross_cap"] = cfg["G"]
        if "xrp" in cfg:
            base_sl = kw.get("m_sleeve_sl", 4.0)
            xa = cols.index("XRPUSDT")
            kw["sleeve_sl_coin"] = lambda i, a, xa=xa, x=cfg["xrp"], b=base_sl: x if a == xa else b
        if "bm" in cfg:
            trade["book_mult"] = cfg["bm"]

        bk = books_bear if cfg.get("bear") else books
        if cfg.get("nobook"):
            bk = bk * 0.0
        eu.simulate(bk, opens, prep, trade=trade, win_start=5, events=ev, **kw)
        lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1))
        first = int(np.argmax(lv))
        base = cap["eq"][first - 1] if first > 0 else 1.0
        out[name] = dict(t=[str(x) for x in cap["idx"][lv] + pd.Timedelta(hours=8)], eq=(cap["eq"][lv] / base).tolist(), eq_min=(cap["eq_min"][lv] / base).tolist())
        out[name]["events"] = [{k: e.get(k) for k in ("t", "symbol", "kind", "price", "weight", "ret", "rung")} for e in ev]
        if name == "G2" and shift == 0:
            print("event sample", [e for e in ev if e["kind"].startswith("rung")][:3], flush=True)
        print(shift, name, "missed", miss[0], "rungs", eu.RUNGS_USED,  round(out[name]["eq"][-1], 3), flush=True)
    return shift, out


def stats(runs, row, ys):
    yy = [rm.year_reset(runs, row, y) for y in ys]
    geo = 100 * (np.prod([1 + y["R"] / 100 for y in yy]) ** (1 / len(yy)) - 1)
    return dict(R=round(float(geo), 3), W=min(y["R"] for y in yy), DD=max(y["DD"] for y in yy), losing=sum(y["R"] < 0 for y in yy),
                years=[(y["R"], y["DD"]) for y in yy])


def rank_key(m):
    ok = m["DD"] <= 20 and m["losing"] == 0
    if ok:
        return (2, int(m["R"] >= 5), m["W"], m["R"])
    g = np.minimum([m["R"] / 8, m["W"] / 5, 15 / max(m["DD"], 1e-6)], 1.2)
    return (1 if m["losing"] == 0 else 0, 0, float(0.5 * g.min() + 0.5 * g.mean()), m["R"])


def main():
    cache = HERE / f"runs_{TAG}.pkl"
    if cache.exists():
        runs = pickle.loads(cache.read_bytes())
    else:
        with Pool(2) as pool:
            runs = dict(pool.map(worker, range(4), chunksize=1))
        cache.write_bytes(pickle.dumps(runs))
    ref = pickle.loads((HERE.parent / "align4p/align4p_runs.pkl").read_bytes())
    for k in range(4):
        runs[k]["G2"] = ref[k]["G2"]
    out = {"dev": {r: stats(runs, r, [0, 1, 2, 3]) for r in ["G2", *RUNS]}}
    for r, m in out["dev"].items():
        print("DEV", r, m, flush=True)
    cand = ["G2", *RUNS]
    pick = max(cand, key=lambda r: rank_key(out["dev"][r]))
    print("PICK (dev only)", pick)
    out["folds"] = {}
    for k in (1, 2, 3):
        ch = max(cand, key=lambda r: rank_key(stats(runs, r, list(range(k)))))
        t, t0 = rm.year_reset(runs, ch, k), rm.year_reset(runs, "G2", k)
        out["folds"][k] = dict(choice=ch, test=t, ref=t0)
        print("FOLD", k, ch, t, "vs G2", t0)
    out["last"] = {r: rm.year_reset(runs, r, 4) for r in sorted({"G2", pick})}
    print("LAST", out["last"])
    for q in ["G2", *RUNS]:
        print("5y", q, stats(runs, q, list(range(5))))
    (HERE / f"result_{TAG}.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
