"""harsig4p: dip ladder spaced by a volatility forecast (see PLAN.md); harness = align4p."""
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
RUNS = {"G2": _G, "H1": dict(_G, sig=1.0), "H2": dict(_G, sig=0.5)}
REF = "G2"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v388 = _load("v388_for_421", RD / "v388" / "v388_bot_stop_distance.py")
rm = _load("reset_for_421", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py")
Y1 = v388.Y1


def har_sigma(M, idx, shift, cols, sig4):
    """Row i = forecast for the holding bar idx[i] + 4h, from bars that closed at or before that open."""
    X, sg = {}, {}
    for s in cols:
        b = M[s].resample("4h", offset=f"{shift}h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).astype(float)
        gk = (.5 * np.log(b.high / b.low) ** 2 - (2 * np.log(2) - 1) * np.log(b.close / b.open) ** 2).clip(lower=0)
        x = pd.DataFrame({f"v{n}": .5 * np.log(gk.rolling(n, min_periods=max(1, int(n * .8))).mean() + 1e-8) for n in (1, 6, 42, 180)}).shift(1)  # row = the bar to forecast
        hr = 2 * np.pi * b.index.hour.to_numpy() / 24
        x["s1"], x["c1"], x["s2"], x["c2"] = np.sin(hr), np.cos(hr), np.sin(2 * hr), np.cos(2 * hr)
        x["we"] = (b.index.dayofweek >= 5).astype(float)
        x["y"] = np.log(np.sqrt(gk) + 1e-4)
        x["sg"] = b.open.pct_change().rolling(360, min_periods=120).std()
        X[s] = x
    F, out = ["v1", "v6", "v42", "v180", "s1", "c1", "s2", "c2", "we"], np.full(sig4.shape, np.nan)
    hold = pd.DatetimeIndex(idx + pd.Timedelta(hours=4))
    A = [pd.Timestamp(f"{y}-09-24", tz="UTC") for y in range(2021, 2027)]
    for k in range(5):
        tr = pd.concat([x[x.index + pd.Timedelta(hours=4) <= A[k] - pd.Timedelta(days=1)] for x in X.values()]).dropna()
        mx, sd = tr[F].mean(), tr[F].std()
        Z = ((tr[F] - mx) / sd).to_numpy()
        w = np.linalg.solve(Z.T @ Z + np.eye(len(F)), Z.T @ (tr.y - tr.y.mean()).to_numpy())
        c = np.median(np.log(tr.sg.to_numpy()) - (tr.y.mean() + Z @ w))
        print(shift, k, "train rows", len(tr), "corr", round(float(np.corrcoef(Z @ w, tr.y)[0, 1]), 3), "vs sig4", round(float(np.corrcoef(np.log(tr.sg), tr.y)[0, 1]), 3), flush=True)
        m = (hold >= (A[k] if k else hold[0])) & (hold < A[k + 1] + pd.Timedelta(days=2))
        for j, s in enumerate(cols):
            out[m, j] = np.exp(c + tr.y.mean() + ((X[s][F].reindex(hold[m]) - mx) / sd).to_numpy() @ w)
    return np.where(np.isfinite(sig4) & np.isfinite(out), out, sig4)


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
    har = har_sigma(M, prep["idx"], shift, list(prep["cols"]), prep["sig4"])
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

        ev, stops, ptr = [], {}, [0]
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

        def corr_size(i, a, r, f, base_size=base_size, rule=rule, kd=kd, cool=cool, nosleeve=cfg.get("sleeve") is False):
            if nosleeve:
                return 0.0
            if cool and cooled(i, a):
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
        pp = dict(prep, sig4_sleeve=np.exp(cfg["sig"] * np.log(har) + (1 - cfg["sig"]) * np.log(prep["sig4"]))) if "sig" in cfg else prep
        eu.simulate(bk, opens, pp, trade=trade, win_start=5, events=ev, **kw)
        lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1))
        first = int(np.argmax(lv))
        base = cap["eq"][first - 1] if first > 0 else 1.0
        out[name] = dict(t=[str(x) for x in cap["idx"][lv] + pd.Timedelta(hours=8)], eq=(cap["eq"][lv] / base).tolist(), eq_min=(cap["eq_min"][lv] / base).tolist())
        out[name]["events"] = [{k: e.get(k) for k in ("t", "symbol", "kind", "price", "weight", "ret", "rung")} for e in ev]
        if name == "G2" and shift == 0:
            print("event sample", [e for e in ev if e["kind"].startswith("rung")][:3], flush=True)
        print(shift, name, round(out[name]["eq"][-1], 3), flush=True)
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
    cache = HERE / "harsig4p_runs.pkl"
    if cache.exists():
        runs = pickle.loads(cache.read_bytes())
    else:
        with Pool(1, maxtasksperchild=1) as pool:
            runs = dict(pool.map(worker, range(4), chunksize=1))
        cache.write_bytes(pickle.dumps(runs))
    out = {"dev": {r: stats(runs, r, [0, 1, 2, 3]) for r in RUNS}}
    for r, m in out["dev"].items():
        print("DEV", r, m, flush=True)
    cand = ["G2", "H1", "H2"]
    pick = max(cand, key=lambda r: rank_key(out["dev"][r]))
    print("PICK (dev only)", pick)
    out["folds"] = {}
    for k in (1, 2, 3):
        ch = max(cand, key=lambda r: rank_key(stats(runs, r, list(range(k)))))
        t, t0 = rm.year_reset(runs, ch, k), rm.year_reset(runs, "G2", k)
        out["folds"][k] = dict(choice=ch, test=t, ref=t0)
        print("FOLD", k, ch, t, "vs G2", t0)
    if pick != "G2" and "last" in sys.argv:
        out["last"] = {r: rm.year_reset(runs, r, 4) for r in ("G2", pick)}
        print("LAST", out["last"])
    (HERE / "harsig4p_result.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
