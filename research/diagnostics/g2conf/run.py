"""PLAN.md: g2noise/run.py with other size-versus-confidence slopes. run.py run | score [last]"""
import gc
import importlib.util
import json
import pickle
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
HERE = ROOT / "research/tournament/oc_d1c2"
RD = ROOT / "research/parallel/rounds/parallel-20260906-r2"
TABLES = RD / "v376" / "tables_hidden"
V421 = RD / "v421"
TMP = HERE / "tmp"
CACHE_DEV = TMP / "runs_dev.pkl"
CACHE_LAST = TMP / "runs_last.pkl"
DS = ROOT / "research/tournament/oc_downshare"
CH = ROOT / "research/tournament/oc_chronos"

sys.path.insert(0, str(HERE))
from tilt_rule import ANCH5, assign_mult, ensemble_agree, ensemble_avg  # noqa: E402

DEV0 = pd.Timestamp("2021-09-24", tz="UTC")
DEV1 = pd.Timestamp("2025-09-24", tz="UTC")
Y1 = pd.Timestamp("2026-09-23", tz="UTC")
RUNG_KINDS = ("rung_tp", "rung_sl", "rung_timeout")
HEARTBEAT_S = 600

_stop_hb = threading.Event()


def heartbeat(tag):
    while not _stop_hb.wait(HEARTBEAT_S):
        print(f"[hb {datetime.now(timezone.utc):%H:%M:%S}Z] {tag} alive",
              flush=True)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_shift_feat(shift):
    """{(sym, T): (risk_D1, ch_q10)} for one phase shift (None if missing)."""
    d = pd.read_parquet(DS / "downshare_features_4shift.parquet",
                        columns=["sym", "shift", "T", "risk_D1"])
    d = d[d["shift"] == shift]
    dd = {}
    for sym, t, r in zip(d["sym"], d["T"], d["risk_D1"]):
        dd[(str(sym), pd.Timestamp(t))] = float(r)
    c = pd.read_parquet(CH / "chronos_features_4shift.parquet",
                        columns=["sym", "shift", "T", "ch_q10"])
    c = c[c["shift"] == shift]
    out = {}
    for sym, t, q in zip(c["sym"], c["T"], c["ch_q10"]):
        key = (str(sym), pd.Timestamp(t))
        out[key] = (dd.get(key), float(q))
    # rows only in downshare but not chronos: keep with ch_q10=None
    for key, r in dd.items():
        if key not in out:
            out[key] = (r, None)
    return out


def slope_book(B, kind):
    """|w| -> other slope, same trailing 90-day gross exposure as B (ratio known at the decision bar)."""
    A = B.abs(); X = {"flat": (A >= 0.05).astype(float), "p15": A ** 1.5}[kind]
    k = A.sum(axis=1).rolling(540, min_periods=60).mean() / X.sum(axis=1).rolling(540, min_periods=60).mean().replace(0, np.nan)
    return np.sign(B) * X.mul(k.fillna(k.dropna().iloc[0] if k.notna().any() else 1.0), axis=0)


def slope_dip(hist):
    """{T: scale} that keeps the trailing 90-day mean of size^2 equal to that of size."""
    t = pd.read_parquet(hist.R2_TABLE); g = t.assign(q=t["size"] ** 2).groupby("T")[["size", "q"]].mean().rolling(540, min_periods=60).mean()
    return (g["size"] / g["q"]).fillna(1.0).to_dict()


def run_shift(shift, variants, stage, fits_d1, fits_c2):
    """One phase; returns {variant: {run, wins, mult}} (run in v414 format)."""
    sys.path.insert(0, str(ROOT / "research/diagnostics/phase_offset_full"))
    import phase_offset_full as pof
    tag = f"{stage}_s{shift}"
    pod = pof._load(f"pod_d1c2_{stage}_{shift}",
                    ROOT / "research/diagnostics/phase_offset_dips/phase_offset_dips.py")
    hist = pof._load(f"hist_d1c2_{stage}_{shift}", ROOT / "backend/history_tm.py")
    v221 = pof._load(f"v221_d1c2_{stage}_{shift}", pof.RD / "v221/v221_grid_hysteresis.py")
    fw = pof._load(f"fw_d1c2_{stage}_{shift}", ROOT / "scripts/forward_v205.py")
    eu, v216 = v221.eu, v221.v216
    cap = {}
    eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(
        idx=idx, eq=eq.copy(), eq_min=eq_min.copy()) or {}
    sh = pd.Timedelta(hours=shift)
    last = (stage == "last")
    live0 = DEV0 + sh
    live1 = (Y1 if last else DEV1) + sh
    eu.v110.START, eu.v110.END = live0, live1
    books154, _opens_std = eu.er.v154_books()
    std_idx = books154.index if last else books154.index[books154.index <= DEV1 + pd.Timedelta(hours=4)]
    cols = list(books154.columns)
    M = pod.minutes()
    opens, prep = pof.prep_idx(M, std_idx + sh, shift, cols)
    del M
    gc.collect()
    idx, cols = prep["idx"], list(prep["cols"])
    std_books = fw.research_books_d2(eu).reindex(books154.index).fillna(0.0)[cols]
    books = std_books.reindex(idx, method="ffill").fillna(0.0)
    btc = _opens_std["BTCUSDT"].reindex(books154.index)
    bear = (btc < btc.rolling(1200, min_periods=600).mean()).to_numpy()
    sb = std_books.copy()
    sb.loc[bear] = sb.loc[bear].where(sb.loc[bear] <= 0, sb.loc[bear] * 0.5)
    books_bear = sb.reindex(idx, method="ffill").fillna(0.0)
    hist.R2_TABLE = TABLES / f"r2_table_s{shift}.parquet"

    feat = load_shift_feat(shift)
    T_arr = idx + pd.Timedelta(hours=4)
    anch_ns = np.array([pd.Timestamp(a, tz="UTC").value for a in ANCH5])
    y_of_i = np.clip(np.searchsorted(anch_ns, T_arr.values.astype(np.int64),
                                     side="right") - 1, 0, 4)
    if not last:
        assert int(y_of_i.max()) <= 4, y_of_i.max()
    T_list = list(T_arr)

    def ens_mult(variant, y, key):
        f1 = fits_d1[ANCH5[y]]
        f2 = fits_c2[ANCH5[y]]
        rd, q = feat.get(key, (None, None))
        risk_d = float(rd) if rd is not None and np.isfinite(rd) else float("nan")
        risk_c = -q if q is not None and np.isfinite(q) else float("nan")
        m_d1 = assign_mult(risk_d, f1["direction"], f1["q20"], f1["q80"], 1.25, 0.75)
        m_c2 = assign_mult(risk_c, f2["direction"], f2["q20"], f2["q80"], 1.25, 0.75)
        if variant == "C2":
            return m_c2
        if variant == "D1":
            return m_d1
        if variant == "AVG":
            return ensemble_avg(m_d1, m_c2)
        return ensemble_agree(m_d1, m_c2)

    out = {}; dscale = slope_dip(hist)
    for tagv in variants:
        variant, draw = tagv.split("#")
        g = np.random.default_rng(1000 + int(draw)) if draw != "x" else None
        bk_ = slope_book(books_bear, "flat" if variant == "B0" else "p15") if variant in ("B0", "B15", "BD", "BD90", "BD80", "BD85") else books_bear
        bk_ = bk_ * {"BD90": 0.9, "BD80": 0.8, "BD85": 0.85, "REF85": 0.85}.get(variant, 1.0)
        nb_ = 1 + g.normal(0, .05, books_bear.shape) if g is not None else 1.0
        nd_ = 1 + g.normal(0, .05, books_bear.shape) if g is not None else np.ones(books_bear.shape)
        t0 = time.time()
        kw, trade = pof.pipe_setup("v321", hist, v221, v216, idx, cols, True)
        O, C, sg = prep["O"], prep["C"], prep["sig4"]
        base_size = kw["sleeve_fill_size"]

        def dsz(i, a, r, f, base_size=base_size, variant=variant):
            if variant == "D0": return 1.0
            z = base_size(i, a, r, f)
            return z * z * dscale.get(T_list[i], 1.0) if variant in ("D2", "BD", "BD90", "BD80", "BD85") else z

        msum = [0.0] * 5
        mcnt = [0] * 5

        def tilt(i, a, variant=variant):
            y = int(y_of_i[i])
            if True:
                m = 1.0
            else:
                m = ens_mult(variant, y, (cols[a], T_list[i]))
            msum[y] += m
            mcnt[y] += 1
            return m

        def corr_size(i, a, r, f, base_size=base_size):
            m = f - 1
            n = 0
            for b in range(len(cols)):
                if b == a or not (np.isfinite(O[i, 0, b]) and np.isfinite(C[i, m, b]) and np.isfinite(sg[i][b])):
                    continue
                n += float(C[i, m, b]) <= float(O[i, 0, b]) * (1 - 2.5 * float(sg[i][b]))
            mult = 1.0 / (1 + n)
            return mult * 1.7 * nd_[i, a] * tilt(i, a) * dsz(i, a, r, f)

        kw["sleeve_fill_size"] = corr_size
        kw["risk_mult"] = lambda i, e: 1.0
        kw["sleeve_risk_budget"] = kw.get("sleeve_risk_budget", 0.26) * 1.0 * 1.7
        kw["sleeve_gross_cap"] = 2.0

        ev = []
        eu.simulate(bk_ * nb_, opens, prep, trade=trade, win_start=5, events=ev, **kw)
        lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1))
        first = int(np.argmax(lv))
        base = cap["eq"][first - 1] if first > 0 else 1.0
        run = dict(t=[str(x) for x in cap["idx"][lv] + pd.Timedelta(hours=8)],
                   eq=(cap["eq"][lv] / base).tolist(),
                   eq_min=(cap["eq_min"][lv] / base).tolist())
        years = []
        for y, a in enumerate(ANCH5):
            if not last and y == 4:
                years.append(dict(nb=0, wb=0, nr=0, wr=0))
                continue
            a0 = pd.Timestamp(a, tz="UTC") + sh
            a1 = min(a0 + pd.Timedelta(days=365), live1)
            evy = [e for e in ev if a0 <= pd.Timestamp(e["t"]) < a1 + pd.Timedelta(hours=8)]
            ts = v216.v213.trade_stats(evy)
            nb, wb = 0, 0
            for _k, v in (ts.items() if isinstance(ts, dict) else []):
                if isinstance(v, dict) and v.get("trades"):
                    nb += int(v["trades"])
                    wb += int(round(float(v.get("win_rate") or 0.0) * int(v["trades"])))
            rr = [float(e["ret"]) for e in evy if e["kind"] in RUNG_KINDS and "ret" in e]
            years.append(dict(nb=nb, wb=wb, nr=len(rr), wr=int(sum(r > 0 for r in rr))))
        mult = {str(y): dict(sized_mean=round(msum[y] / mcnt[y], 6) if mcnt[y] else None,
                             n_sized=int(mcnt[y])) for y in range(5)}
        out[tagv] = dict(expo=float(bk_.abs().sum(axis=1)[540:].mean()), run=run, wins=years, mult=mult)
        print(f"{tag} {tagv} eq_end={run['eq'][-1]:.4f} "
              f"elapsed={(time.time() - t0) / 60:.1f}min", flush=True)
        del ev
        gc.collect()
    del opens, prep, books
    gc.collect()
    return shift, out



ROWS = ["REF", "B0", "B15", "D0", "D2", "BD", "BD90", "BD80", "REF85", "BD85"]; DRAWS = 10


def main(stage="dev"):
    P = OUT / ("runs.pkl" if stage == "dev" else "runs_last.pkl"); res = pickle.loads(P.read_bytes()) if P.exists() else {}; f1 = json.loads((DS / "fits.json").read_text())["D1"]; f2 = json.loads((CH / "fits.json").read_text())
    if len(sys.argv) > 3: ROWS[:] = sys.argv[3].split(",")
    for shift in range(4):
        need = [v for v in ["REF#x"] + [f"{r}#{d}" for d in range(DRAWS) for r in ROWS] if v not in res.get(shift, {})]
        if need: res.setdefault(shift, {}).update({k: dict(run=v["run"], expo=v["expo"]) for k, v in run_shift(shift, need, stage, f1, f2)[1].items()}); P.write_bytes(pickle.dumps(res))


def score(stage="dev"):
    rm = _load("rm_noise", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); res = pickle.loads((OUT / ("runs.pkl" if stage == "dev" else "runs_last.pkl")).read_bytes()); runs = {s: {k: v["run"] for k, v in r.items()} for s, r in res.items()}; ys = range(4) if stage == "dev" else [4]
    def m(k): y = [rm.year_reset(runs, k, i) for i in ys]; R = [q["R"] for q in y]; return [100 * (np.prod([1 + r / 100 for r in R]) ** (1 / len(R)) - 1), min(R), max(q["DD"] for q in y)] + R
    ROWS[:] = [r for r in ROWS if f"{r}#0" in runs[0]]
    print("REF without noise", np.round(m("REF#x"), 3)); z = {r: np.array([m(f"{r}#{d}") for d in range(DRAWS)]) for r in ROWS}; out = {}
    for r in ROWS:
        d = z[r] - z["REF"]; t = d[:, 0].mean() / max(d[:, 0].std(ddof=1), 1e-9) * DRAWS ** .5; out[r] = dict(mean=z[r].mean(0).round(3).tolist(), sd=z[r].std(0, ddof=1).round(3).tolist(), gain=d.mean(0).round(3).tolist(), t=round(float(t), 1), better=int((d[:, 0] > 0).sum()))
        print(r, "R / worst / DD / years", out[r]["mean"], "sd", out[r]["sd"][:3]); print("     gain", out[r]["gain"], "t", out[r]["t"], "better in", out[r]["better"], "of", DRAWS)
        print("     mean book gross", round(float(np.mean([res[s][f"{r}#0"]["expo"] for s in range(4)])), 3))
    (OUT / f"result_{stage}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    (main if sys.argv[1] == "run" else score)(*(sys.argv[2:3]))
