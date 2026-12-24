"""PLAN.md round 2 B: M5 with weak signals not opened / steeper sizes. Every clock is one person's account. manual.py run | score [last]"""
import gc, importlib.util, pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; ROWS = ["M5", "SK10", "P15", "PS"]; DRAWS = 10
sp = importlib.util.spec_from_file_location("g2conf_run", H / "run.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)


def run_shift(shift, need, last):
    sys.path.insert(0, str(ROOT / "research/diagnostics/phase_offset_full")); import phase_offset_full as pof
    tag = f"m{int(last)}_{shift}"; pod = pof._load(f"pod{tag}", ROOT / "research/diagnostics/phase_offset_dips/phase_offset_dips.py"); hist = pof._load(f"hist{tag}", ROOT / "backend/history_tm.py")
    v221 = pof._load(f"v221{tag}", pof.RD / "v221/v221_grid_hysteresis.py"); fw = pof._load(f"fw{tag}", ROOT / "scripts/forward_v205.py"); eu, v216 = v221.eu, v221.v216; cap = {}
    eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(idx=idx, eq=eq.copy(), eq_min=eq_min.copy()) or {}
    sh = pd.Timedelta(hours=shift); live0, live1 = R.DEV0 + sh, (R.Y1 if last else R.DEV1) + sh; eu.v110.START, eu.v110.END = live0, live1
    b154, _ = eu.er.v154_books(); std = b154.index if last else b154.index[b154.index <= R.DEV1 + pd.Timedelta(hours=4)]; M = pod.minutes(); opens, prep = pof.prep_idx(M, std + sh, shift, list(b154.columns)); del M; gc.collect()
    idx, cols = prep["idx"], list(prep["cols"]); B = fw.research_books_d2(eu).reindex(b154.index).fillna(0.0)[cols].reindex(idx, method="ffill").fillna(0.0); hist.R2_TABLE = R.TABLES / f"r2_table_s{shift}.parquet"; out = {}
    for k in need:
        row, d = k.split("#"); g = np.random.default_rng(1000 + int(d)) if d != "x" else None; nb = 1 + g.normal(0, .05, B.shape) if g is not None else 1.0; nd = 1 + g.normal(0, .05, B.shape) if g is not None else np.ones(B.shape); t0 = time.time()
        kw, trade = pof.pipe_setup("v367", hist, v221, v216, idx, cols, True); bs = kw["sleeve_fill_size"]; kw["sleeve_fill_size"] = lambda i, a, r, f: nd[i, a] * bs(i, a, r, f)
        if row in ("SK10", "PS"): pol = trade["policy"]; trade = dict(trade, policy=lambda i, a, st, pol=pol: "wait" if st["pos"] == 0 and abs(st["tg"]) < .10 * trade["book_mult"] - 1e-12 else pol(i, a, st))
        ev = []; eu.simulate((R.slope_book(B, "p15") if row in ("P15", "PS") else B) * nb, opens, prep, trade=trade, win_start=5, events=ev, **kw)
        lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1)); f = int(np.argmax(lv)); base = cap["eq"][f - 1] if f else 1.0; ev = [e for e in ev if pd.Timestamp(e["t"]) >= (R.DEV1 if last else R.DEV0)]; n = lambda *q: sum(e["kind"] in q for e in ev)
        out[k] = dict(t=[str(x) for x in cap["idx"][lv] + pd.Timedelta(hours=8)], eq=(cap["eq"][lv] / base).tolist(), eq_min=(cap["eq_min"][lv] / base).tolist(), orders=n("order_issue"), acts=n("book_add", "book_reduce", "book_close"), fills=n("book_fill"), dips=n("rung_fill"))
        print(tag, k, round(out[k]["eq"][-1], 3), "orders", out[k]["orders"], "fills", out[k]["fills"], f"{time.time() - t0:.0f}s", flush=True)
    return out


def main(stage="dev"):
    P = H / f"manual_{stage}.pkl"; res = pickle.loads(P.read_bytes()) if P.exists() else {}
    for s in range(4):
        need = [v for v in ["M5#x"] + [f"{r}#{d}" for d in range(DRAWS) for r in ROWS] if v not in res.get(s, {})]
        if need: res.setdefault(s, {}).update(run_shift(s, need, stage == "last")); P.write_bytes(pickle.dumps(res))


def score(stage="dev"):
    rm = R._load("rm_m", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); res = pickle.loads((H / f"manual_{stage}.pkl").read_bytes()); ys = range(4) if stage == "dev" else [4]; weeks = 365 * len(ys) / 7
    def one(s, k): y = [rm.year_reset({q: {k: res[s][k]} for q in range(4)}, k, i) for i in ys]; r = [q["R"] for q in y]; return [100 * (np.prod([1 + x / 100 for x in r]) ** (1 / len(r)) - 1), min(r), max(q["DD"] for q in y)] + r
    print("M5 without noise, clock by clock", [np.round(one(s, "M5#x"), 2).tolist() for s in range(4)]); z = {r: np.array([[one(s, f"{r}#{d}") for s in range(4)] for d in range(DRAWS)]) for r in ROWS}
    for r in ROWS:
        d = (z[r] - z["M5"]).mean(1); c = (z[r] - z["M5"]).mean(0)[:, 0]; t = d[:, 0].mean() / max(d[:, 0].std(ddof=1), 1e-9) * DRAWS ** .5; w = {q: round(np.mean([res[s][f"{r}#{i}"][q] for s in range(4) for i in range(DRAWS)]) / weeks, 1) for q in ("orders", "fills", "acts", "dips")}
        print(f"{r:5s} mean / worst / DD / years", z[r].mean((0, 1)).round(2).tolist(), "| gain", d.mean(0).round(3).tolist(), "t", round(float(t), 1), "by clock", c.round(2).tolist(), "| per week", w)


if __name__ == "__main__": (main if sys.argv[1] == "run" else score)(*(sys.argv[2:3]))
