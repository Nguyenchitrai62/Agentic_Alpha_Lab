"""PLAN.md: rawnets/run.py with the trader network on the trend part. Rows SEQ_<code>: X exactness check, E0 share 1 with the freed execution, 1a 1b 2a 2b networks T1 T2 and their trainings, c.. constant and s.. day-shuffled controls. run.py run dev|last <clock> <rows>"""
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


def bybit_minutes(M):
    out = {}
    for c in list(M):
        b = pd.read_parquet(ROOT / f"data/raw/bybit_linear_1m_20261004/{c}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); b["open_time"] = pd.to_datetime(b["open_time"], unit="ms", utc=True); b = b.set_index("open_time"); a = M.pop(c)
        a = a[(a.index >= pd.Timestamp("2021-05-01", tz="UTC")) & (a.index < b.index[0])]; out[c] = pd.concat([a.astype("float64"), b[b.index <= pd.Timestamp("2026-09-24", tz="UTC")]]); del a, b; gc.collect()
    return out


SPLIT = {k: (1., 1.2) for k in ("K12C", "FLOW_20", "FLOW_50", "SEQ", "GBM", "SHUF", "MEAN", "TP", "NEAR", "HOLD", "SEQ2", "SEQH", "PREM1", "PREM2", "DV1", "DV2", *(f"{b}_{q}" for b in ("SEQ", "SEQ2") for q in ("X", "S6", "BO", "LO", "E0", "F05", "F20", "Xs", "E0s", "F05s", "F20s", *(f"{u}{v}{w}" for u in ("", "c", "s") for v in "12NHM" for w in "ab"))))} | {"K15S": (1., 1.5), "G2S": (1., 1.7), "G2S2": (1., 1.7)}


def member_books(kind, eu, opens, std, bear, idx):
    share = int(kind.split("_")[1]) / 100; x = share * pd.read_parquet(OUT / "FLOW.parquet")[list(std.columns)].reindex(std.index).fillna(0.0) + (1 - share) * std
    x.loc[bear] = x.loc[bear].where(x.loc[bear] <= 0, x.loc[bear] * 0.5); return x.reindex(idx, method="ffill").fillna(0.0)


def crash_mult(kind, shift, cols):
    """{(bar index minute, coin, rung): x0.5 / x1 / x1.5}: cut points from the training rows of each anchor."""
    m, names = {}, ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
    for a in range(5):
        z = dict(np.load(ROOT / {"SEQ2": "artifacts/kaggle_crash/seed2/out", "SEQH": "artifacts/kaggle_crash17/out", "PREM1": "artifacts/kaggle_prem/out1", "PREM2": "artifacts/kaggle_prem/out2", "DV1": "artifacts/kaggle_dvol/out1", "DV2": "artifacts/kaggle_dvol/out2"}.get(kind, "artifacts/kaggle_crash/out") / f"crash_{a}.npz")); k = z["clock"] == shift; src = "seq" if kind in ("SHUF", "MEAN", "NEAR", "SEQ2", "SEQH", "PREM1", "PREM2", "DV1", "DV2") else kind.lower(); p, (lo, hi) = z[src][k], z[src + "_cut"]; w = np.where(p >= hi, 1.5, np.where(p <= lo, .5, 1.))
        if kind == "NEAR":  # as scripts/crash_shadow.py: bids farther than 2 sigma from the price keep x1
            if a == 0: D = np.load(ROOT / "artifacts/kaggle_crash/data/crash.npz"); mj = (D["coin"] < 5) & (D["clock"] == shift); tb = D["tab"][mj]; G_ = {(int(t), int(c), int(g)): float(v) for t, c, g, v in zip(D["T"][mj], D["coin"][mj], D["rung"][mj], tb[:, 0] + tb[:, 7])}
            w = np.where([G_[(int(t), int(c), int(g))] > 2. for t, c, g in zip(z["T"][k], z["coin"][k], z["rung"][k])], 1., w)
        if kind == "MEAN": print("   year", a, "average size factor", round(float(w.mean()), 3), flush=True); w = np.full(len(w), w.mean())  # exposure control
        if kind == "SHUF":  # timing control: the same factors, whole days swapped at random inside the year (same swap on every clock)
            dd = z["T"][k] // 1440; days = np.unique(z["T"] // 1440); to = dict(zip(days, np.random.default_rng(50 + a).permutation(days))); pool = {d: w[dd == d] for d in np.unique(dd)}; rg = np.random.default_rng(shift); w = np.array([rg.choice(pool[to[d]]) if to[d] in pool else rg.choice(w) for d in dd])
        m.update({(int(t), names[c], int(g)): float(q) for t, c, g, q in zip(z["T"][k], z["coin"][k], z["rung"][k], w)})
    return m


def ask_everywhere(eu):
    """engine_user.simulate with sleeve_exit_agent asked at every minute after the fill (the frozen engine asks only deep under water)."""
    import inspect
    src = inspect.getsource(eu.simulate) if not hasattr(eu, "_hold_src") else eu._hold_src; a = "if (c_ + 1) % 5 == 0 and Ca[c_] <= lv * (1 - 2 * sg) and sleeve_exit_agent("; assert src.count(a) == 1; ns = dict(eu.__dict__); exec(compile(src.replace(a, "if sleeve_exit_agent("), "engine_hold", "exec"), ns); f = ns["simulate"]; f.__globals__.update(eu.__dict__); return f


def hold_forecasts(shift):
    m, names = {}, ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
    for a in range(5): z = dict(np.load(ROOT / f"artifacts/kaggle_hold/out/hold_{a}.npz")); k = z["clock"] == shift; m.update({(int(t), names[c], int(g), int(q), int(d)): float(p) for t, c, g, q, d, p in zip(z["T"][k], z["coin"][k], z["rung"][k], z["tp"][k], z["dt"][k], z["pred"][k])})
    return m


def tp_levels(shift):
    m, names = {}, ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
    for a in range(5): z = dict(np.load(ROOT / f"artifacts/kaggle_tp/out/tp_{a}.npz")); k = z["clock"] == shift; m.update({(int(t), names[c], int(g)): (.5, 1., 1.5, 2.)[b] for t, c, g, b in zip(z["T"][k], z["coin"][k], z["rung"][k], z["pred"][k].argmax(1))})
    return m


def shares(code, shift, cols):
    """{(minute of the open, coin): share of the wanted position}"""
    if code[0] in "XEFLSB": return None
    kind, v, w = (code[0] if len(code) == 3 else ""), code[-2], code[-1]; names, m = ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"], {}
    if v == "M":  # market_state: 1 + half the standardised forecast
        q_ = ROOT / "research/diagnostics/market_state/trend_last.parquet"; d = pd.concat([pd.read_parquet(ROOT / "research/diagnostics/market_state/trend.parquet"), *([pd.read_parquet(q_)] if q_.exists() else [])], ignore_index=True); d["p"] = np.clip(1 + .5 * d["GB" if w == "a" else "GB2"], 0, 1.5); d["yr"] = np.searchsorted([int(pd.Timestamp(x, tz="UTC").timestamp()) // 60 for x in ANCH5], d["T"], side="right") - 1
        if kind == "c": d["p"] = d.groupby("yr").p.transform("mean")
        if kind == "s":
            for a, g in d.groupby("yr"): days = np.unique(g["T"] // 1440); to = dict(zip(days.tolist(), np.random.default_rng(70 + a).permutation(days).tolist())); q = dict(zip(zip(g["T"], g.coin, g.clock), g.p)); d.loc[g.index, "p"] = [q.get((to[t // 1440] * 1440 + t % 1440, x, y), g.p.mean()) for t, x, y in zip(g["T"], g.coin, g.clock)]
        d = d[d.clock == shift]; return {(int(t), names[int(x)]): float(y) for t, x, y in zip(d["T"], d.coin, d.p)}
    for a in range(5):
        gen2 = v in "NH"; z = dict(np.load(ROOT / (f"artifacts/kaggle_trader2/out/share_n_{a}.npz" if gen2 else f"artifacts/kaggle_trader/out/share_t{v}_{a}.npz")))
        if gen2: z["p0"], z["p1"] = z["p0"] * z["k"][0], z["p1"] * z["k"][1]  # generation 2: the constant that keeps last year's risk; H = half way to 1
        if v == "H": z["p0"], z["p1"] = (1 + z["p0"]) / 2, (1 + z["p1"]) / 2
        k = z["clock"] == shift; T, c, p = z["T"][k], z["coin"][k], z["p0" if w == "a" else "p1"][k].astype(float)
        if kind == "c": p = np.full(len(p), float(z["p0" if w == "a" else "p1"].mean()))
        if kind == "s": days = np.unique(z["T"] // 1440); to = dict(zip(days.tolist(), np.random.default_rng(70 + a).permutation(days).tolist())); q = {(int(t), int(x)): y for t, x, y in zip(T, c, p)}; mean = p.mean(); p = np.array([q.get((to[int(t) // 1440] * 1440 + int(t) % 1440, int(x)), mean) for t, x in zip(T, c)])
        m.update({(int(t), names[int(x)]): float(y) for t, x, y in zip(T, c, p)})
    return m


def shared_engine(eu, stress=False):
    """engine_user.simulate with a share per bar and coin on the wanted trend position, after the signal threshold"""
    import inspect
    src = inspect.getsource(eu.simulate); a = 'tg = tg * P.get("book_mult", 1.0)'; assert src.count(a) == 1; ns = dict(eu.__dict__); ns.update(dict(MAKER=4e-4, TAKER=7e-4) if stress else {}); exec(compile(src.replace(a, 'tg = tg * P.get("book_mult", 1.0) * (P["share"](i, a) if "share" in P else 1.0)'), "engine_share", "exec"), ns); return ns["simulate"]


def used_mult(m, used, key): used.append(key in m); return m.get(key, 1.0)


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
    M = bybit_minutes(pod.minutes())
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

    out = {}
    for tagv in variants:
        variant, draw = tagv.split("#")
        g = np.random.default_rng(1000 + int(draw)) if draw != "x" else None
        bk_ = books_bear if not variant.startswith("FLOW") else member_books(variant, eu, _opens_std, std_books, bear, idx)
        nb_ = 1 + g.normal(0, .05, books_bear.shape) if g is not None else 1.0
        nd_ = 1 + g.normal(0, .05, books_bear.shape) if g is not None else np.ones(books_bear.shape)
        t0 = time.time()
        kw, trade = pof.pipe_setup("v321", hist, v221, v216, idx, cols, True)
        bm, kd = SPLIT[variant]; trade["book_mult"] = bm; kw["sleeve_start"] = 16
        code = variant.split("_")[1] if "_" in variant else ""; variant = variant.split("_")[0]
        O, C, sg = prep["O"], prep["C"], prep["sig4"]
        base_size = kw["sleeve_fill_size"]; cm = crash_mult("SEQ2" if variant == "G2S2" else "SEQ" if variant in ("K15S", "G2S", "TP", "HOLD") else variant, shift, cols) if variant in ("SEQ", "GBM", "SHUF", "MEAN", "K15S", "G2S", "TP", "NEAR", "HOLD", "SEQ2", "SEQH", "G2S2", "PREM1", "PREM2", "DV1", "DV2") else None
        if cm is not None: bs0, used = base_size, []; base_size = lambda i, a, r, f: bs0(i, a, r, f) * used_mult(cm, used, (T_list[i].value // 60_000_000_000, cols[a], r))
        msum = [0.0] * 5
        mcnt = [0] * 5

        def tilt(i, a, variant=variant):
            y = int(y_of_i[i])
            if False:
                m = 1.0
            else:
                m = ens_mult("C2", y, (cols[a], T_list[i]))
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
            return mult * kd * nd_[i, a] * tilt(i, a) * base_size(i, a, r, f)

        kw["sleeve_fill_size"] = corr_size
        sim = eu.simulate
        if variant == "HOLD":
            hf, tp1, asked, sold = hold_forecasts(shift), kw["sleeve_tp"], [0], [0]; sim = ask_everywhere(eu)
            def hold_exit(i, a, r, f, c_, lv, sg):
                if c_ - f not in (15, 45, 105) or c_ > 234: return False
                p = hf.get((T_list[i].value // 60_000_000_000, cols[a], r, 15 if tp1(i, a, r, f) > 1.25 else 10, c_ - f)); asked[0] += p is not None; s_ = p is not None and p < -.10; sold[0] += s_; return s_
            kw["sleeve_exit_agent"] = hold_exit
        if variant == "TP": tl, tp0 = tp_levels(shift), kw["sleeve_tp"]; kw["sleeve_tp"] = lambda i, a, r, f: tl.get((T_list[i].value // 60_000_000_000, cols[a], r)) or tp0(i, a, r, f)
        kw["risk_mult"] = lambda i, e: 1.0
        if code:
            sim, sm, pol0, seen = shared_engine(eu, code[-1] == "s" and code[0] in "XEF"), shares(code, shift, cols), trade["policy"], []
            def share(i, a):
                if sm is None: return 1.0
                v = sm.get((T_list[i].value // 60_000_000_000, cols[a])); seen.append(v is not None); return 1.0 if v is None else v if v >= .1 else 0.0
            trade["share"] = share
            def pol_net(i, a, st):
                q = share(i, a)
                if st["pos"] == 0: return "wait" if q == 0 else pol0(i, a, st)
                if st["sgn"] != st["pos"]: return pol0(i, a, st)
                if q == 0: return "close" if "close" in st["valid"] else "hold"
                want, w = abs(st["tg"]), st["w"]; band = (.2 if code[-2:-1] in ("N", "H", "M") else {"F05": .05, "F20": .2}.get(code[:3], .1)) * want / q
                if want - w > band and "add" in st["valid"]: return {"add": want - w}
                if w - want > band and "reduce" in st["valid"]: return {"reduce": min(1.0, 1 - want / w)}
                return "hold"
            if code == "LO": trade["be_k"] = None; kw["m_sl"], kw["m_tp"] = 6., 8.  # rules_alts: stop never moved to the entry, stop at 6 daily sigma
            if code in ("S6", "BO"): kw["m_sleeve_sl"], kw["sleeve_budget_sl"] = {"S6": 6., "BO": 99.}[code], 4.  # dips_alts: wider close stop / only the 8 sigma backstop
            if code[0] not in "XLSB": trade["policy"] = pol_net
        kw["sleeve_risk_budget"] = kw.get("sleeve_risk_budget", 0.26) * max(kd, .01)
        kw["sleeve_gross_cap"] = 2.0

        ev = []
        sim(bk_ * nb_, opens, prep, trade=trade, win_start=5, stop_slip=.5, fill_through_bps=2., events=ev, **kw)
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
        out[tagv] = dict(run=run, wins=years, mult=mult)
        variant == "HOLD" and print("   checkpoints with a forecast", asked[0], "sold", sold[0], flush=True)
        code and print("   trend orders", sum(e["kind"] in ("book_fill", "book_add", "book_reduce", "book_close", "book_stop", "book_tp") for e in ev), flush=True)
        code and seen and print("   bars with a share from the network", round(float(np.mean(seen)), 3), flush=True)
        cm is not None and print("   forecasts found for", round(float(np.mean(used)), 3), "of the fills", flush=True)
        print(f"{tag} {tagv} eq_end={run['eq'][-1]:.4f} "
              f"elapsed={(time.time() - t0) / 60:.1f}min", flush=True)
        del ev
        gc.collect()
    del opens, prep, books
    gc.collect()
    return shift, out



ROWS = list(SPLIT); DRAWS = 5


def main(stage="dev"):
    P = OUT / ("runs.pkl" if stage == "dev" else "runs_last.pkl"); OLD = ROOT / "research/diagnostics/rawnets" / P.name; res = pickle.loads(P.read_bytes()) if P.exists() else {k: {n: v for n, v in x.items() if n.split("#")[0] in ("K12C", "SEQ", "SEQ2")} for k, x in pickle.loads(OLD.read_bytes()).items()}; f1 = json.loads((DS / "fits.json").read_text())["D1"]; f2 = json.loads((CH / "fits.json").read_text())
    if len(sys.argv) > 4: ROWS[:] = sys.argv[4].split(",")
    for shift in ([int(sys.argv[3])] if len(sys.argv) > 3 else range(4)):
        need = [v for v in ["K12C#x"] + [f"{r}#{d}" for d in range(DRAWS) for r in ROWS] if v not in res.get(shift, {})]
        if need: res.setdefault(shift, {}).update({k: dict(run=v["run"], mult=v["mult"]) for k, v in run_shift(shift, need, stage, f1, f2)[1].items()}); P.write_bytes(pickle.dumps(res))


def score(stage="dev"):
    rm = _load("rm_noise", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); res = pickle.loads((OUT / ("runs.pkl" if stage == "dev" else "runs_last.pkl")).read_bytes()); runs = {s: {k: v["run"] for k, v in r.items()} for s, r in res.items()}; ys = range(4) if stage == "dev" else [4]
    def m(k): y = [rm.year_reset(runs, k, i) for i in ys]; R = [q["R"] for q in y]; return [100 * (np.prod([1 + r / 100 for r in R]) ** (1 / len(R)) - 1), min(R), max(q["DD"] for q in y)] + R
    def full(k): z_ = [rm.v388.hourly(runs[q][k], pd.Timestamp("2021-09-24 04:00", tz="UTC"), rm.v388.Y1 if stage == "last" else DEV1) for q in range(4)]; e, m_ = sum(x[0] for x in z_) / 4, sum(x[1] for x in z_) / 4; return 100 * float((1 - m_ / e.cummax()).max())
    ROWS[:] = [r for r in ROWS if all(f"{r}#{DRAWS - 1}" in runs[k] for k in range(4))]
    print("K12C without noise", np.round(m("K12C#x"), 3)); z = {r: np.array([m(f"{r}#{d}") for d in range(DRAWS)]) for r in ROWS}; out = {}
    for r in ROWS:
        d = z[r] - z["K12C"]; t = d[:, 0].mean() / max(d[:, 0].std(ddof=1), 1e-9) * DRAWS ** .5; out[r] = dict(mean=z[r].mean(0).round(3).tolist(), sd=z[r].std(0, ddof=1).round(3).tolist(), gain=d.mean(0).round(3).tolist(), t=round(float(t), 1), better=int((d[:, 0] > 0).sum()))
        print(r, "R / worst / DD / years", out[r]["mean"], "sd", out[r]["sd"][:3]); print("     gain", out[r]["gain"], "t", out[r]["t"], "better in", out[r]["better"], "of", DRAWS)
        w = d[:, 1]; print("     worst-year gain", round(float(w.mean()), 3), "t", round(float(w.mean() / max(w.std(ddof=1), 1e-9) * DRAWS ** .5), 1), "| full-path DD", round(float(np.mean([full(f"{r}#{q}") for q in range(DRAWS)])), 1))
    (OUT / f"result_{stage}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    (main if sys.argv[1] == "run" else score)(*(sys.argv[2:3]))
