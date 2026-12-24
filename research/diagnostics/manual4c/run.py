"""PLAN.md. run.py run dev|last | score dev|last | unseen"""
import torch  # noqa: F401
import gc, importlib.util, pickle, sys, time
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; ROWS = {"M1": ("v315", 1.), "M2": ("v340", 1.), "M3": ("v342", 1.), "M4": ("v362", 1.), "M5": ("v367", 1.), "M5h": ("v367", .5)}; DRAWS = 5; H4 = pd.Timedelta(hours=4)
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "research/diagnostics/phase_offset_full")]
def load(n, p): s = importlib.util.spec_from_file_location(n, ROOT / p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
R = load("g2conf_run", "research/diagnostics/g2conf/run.py")


def one(pof, hist, v221, v216, prep, opens, idx, cols, B, shift, row, d, live0, live1, cap, agents=None):
    """One account. agents = (size, tp) hooks on new data; None = the walk-forward tables."""
    pipe, half = ROWS[row]; g = np.random.default_rng(1000 + int(d)) if d != "x" else None; nb = 1 + g.normal(0, .05, B.shape) if g is not None else 1.0; nd = 1 + g.normal(0, .05, B.shape) if g is not None else np.ones(B.shape)
    kw, trade = pof.pipe_setup(pipe, hist, v221, v216, idx, cols, agents is None); hours = np.asarray((idx + H4).hour); night = (20 + shift) % 24; pol = trade["policy"]
    trade = dict(trade, policy=lambda i, a, st: ("wait" if st["pos"] == 0 else "hold") if hours[i] == night else pol(i, a, st)); rm = hist.M3_R2_RUNG
    if agents: kw["sleeve_fill_size"] = lambda i, a, r, f: agents[0](i, a, rm.get(r, r), f); kw["sleeve_tp"] = lambda i, a, r, f: agents[1](i, a, rm.get(r, r), f)
    qs = []
    if pipe != "v315":
        size, nr, al, memo = kw["sleeve_fill_size"], len(kw["rungs"]), kw.get("align") or (1., 1.), {}
        def hook(i, a, r, f):
            if i not in memo:  # what a person sees at the bar open: every bid of the session at the plan's size, cut to 26 % of the equity at risk
                L = sys._getframe(1).f_locals; sg, tg, rn = L["sig_sl"][i], L["tgt"], L["rn_base"]
                tot = sum(half * nd[i, b] * rn * (al[0] if tg[b] > 0 else al[1]) * size(i, b, k, 0) * (8. * sg[b] + .02) for b in range(len(cols)) if np.isfinite(sg[b]) for k in range(nr)); memo[i] = min(1., .26 / tot) if tot > 0 else 1.; qs.append(memo[i])
            return memo[i] * half * nd[i, a] * size(i, a, r, f)
        kw["sleeve_fill_size"] = hook; kw["sleeve_filter"] = lambda i, a, r: 0. if hours[i] == night else 1.
    ev = []; v221.eu.simulate(B * nb, opens, prep, trade=trade, win_start=15, events=ev, **kw); lv = np.asarray((cap["idx"] >= live0) & (cap["idx"] < live1)); f = int(np.argmax(lv)); base = cap["eq"][f - 1] if f else 1.0
    return dict(t=[str(x) for x in cap["idx"][lv] + 2 * H4], eq=(cap["eq"][lv] / base).tolist(), eq_min=(cap["eq_min"][lv] / base).tolist(), cut=float(np.mean(qs)) if qs else 1., ev=ev)


def setup(tag):
    import phase_offset_full as pof
    hist = pof._load(f"hist{tag}", ROOT / "backend/history_tm.py"); v221 = pof._load(f"v221{tag}", pof.RD / "v221/v221_grid_hysteresis.py"); cap = {}
    v221.eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(idx=idx, eq=eq.copy(), eq_min=eq_min.copy()) or {}; return pof, hist, v221, v221.v216, cap


def run_shift(shift, need, last):
    tag = f"c{int(last)}_{shift}"; pof, hist, v221, v216, cap = setup(tag); eu = v221.eu; pod = pof._load(f"pod{tag}", ROOT / "research/diagnostics/phase_offset_dips/phase_offset_dips.py"); fw = pof._load(f"fw{tag}", ROOT / "scripts/forward_v205.py")
    sh = pd.Timedelta(hours=shift); live0, live1 = R.DEV0 + sh, (R.Y1 if last else R.DEV1) + sh; eu.v110.START, eu.v110.END = live0, live1; b154, _ = eu.er.v154_books(); std = b154.index if last else b154.index[b154.index <= R.DEV1 + H4]
    M = pod.minutes(); opens, prep = pof.prep_idx(M, std + sh, shift, list(b154.columns)); del M; gc.collect(); idx, cols = prep["idx"], list(prep["cols"]); B = fw.research_books_d2(eu).reindex(b154.index).fillna(0.0)[cols].reindex(idx, method="ffill").fillna(0.0)
    hist.R2_TABLE = R.TABLES / f"r2_table_s{shift}.parquet"; out = {}
    for k in need:
        row, d = k.split("#"); t0 = time.time(); x = one(pof, hist, v221, v216, prep, opens, idx, cols, B, shift, row, d, live0, live1, cap); ev = [e for e in x.pop("ev") if pd.Timestamp(e["t"]) >= (R.DEV1 if last else R.DEV0)]; x["fills"] = sum(e["kind"] == "book_fill" for e in ev); x["dips"] = sum(e["kind"] == "rung_fill" for e in ev)
        out[k] = x; print(tag, k, round(x["eq"][-1], 3), "fills", x["fills"], x["dips"], "mean cut", round(x["cut"], 2), f"{time.time() - t0:.0f}s", flush=True)
    return out


def main(stage, only=(0, 1, 2, 3)):
    P = H / f"runs_{stage}.pkl"; res = pickle.loads(P.read_bytes()) if P.exists() else {}
    for s in ([int(sys.argv[3])] if len(sys.argv) > 3 else only):
        need = [v for v in [f"{r}#{d}" for d in range(DRAWS) for r in ROWS] if v not in res.get(s, {})]
        if need: res.setdefault(s, {}).update(run_shift(s, need, stage == "last")); P.write_bytes(pickle.dumps(res))


def score(stage):
    rm = R._load("rm_m4", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); res = pickle.loads((H / f"runs_{stage}.pkl").read_bytes()); ys = range(4) if stage == "dev" else [4]; wk = 365 * len(ys) / 7
    def o1(s, k): y = [rm.year_reset({q: {k: res[s][k]} for q in range(4)}, k, i) for i in ys]; r = [q["R"] for q in y]; return [100 * (np.prod([1 + x / 100 for x in r]) ** (1 / len(r)) - 1), min(r), max(q["DD"] for q in y)] + r
    for r in ROWS:
        z = np.array([[o1(s, f"{r}#{d}") for s in range(4)] for d in range(DRAWS)]); w = {q: round(np.mean([res[s][f"{r}#{i}"][q] for s in range(4) for i in range(DRAWS)]) / wk, 1) for q in ("fills", "dips")}
        print(f"{r:4s} mean {z[..., 0].mean():.2f} worst year {z[..., 1].mean():.2f} DD {z[..., 2].mean():.1f} | by clock mean", z[..., 0].mean(0).round(2).tolist(), "worst", z[..., 1].mean(0).round(2).tolist(), "DD", z[..., 2].mean(0).round(1).tolist(), "| years", z[..., 3:].mean((0, 1)).round(2).tolist(), "| sd of the mean over draws", z[..., 0].mean(1).std(ddof=1).round(2), "| per week", w)


def unseen(start="2026-10-09", end="2026-12-23"):
    """Frozen rules on new data. Later windows: run.py unseen 2026-12-24 <last closed bar>."""
    import prospective_g2 as pg
    start, end = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC"); sc = pg.harness(); so = sc.scorer(start); pg.fetch(so.SYMS, start - pd.Timedelta(days=so.WARM_DAYS), end); fw = pg._load("fwu", "scripts/forward_v205.py"); a, b = fw.live_books("v240_O1"), fw.live_books("v285_CB"); bars = pd.date_range(start - pd.Timedelta(days=9), end - H4, freq="4h")
    w = 0.8 * a.loc[bars] + 0.2 * b.loc[bars]; full = so.load_minutes(end); M = {k: v[v.index < end] for k, v in full.items()}; T = {}
    for shift in range(4):
        pof, hist, v221, v216, cap = setup(f"u{shift}"); live0, live1 = start + pd.Timedelta(hours=shift), end + pd.Timedelta(hours=shift); v221.eu.v110.START, v221.eu.v110.END = live0, live1
        grid = pd.date_range((start - pd.Timedelta(days=so.WARM_DAYS)).floor("4h") + pd.Timedelta(hours=shift), live1 + H4, freq="4h"); opens, prep = pof.prep_idx(M, grid, shift, so.SYMS); idx, cols = prep["idx"], list(prep["cols"]); ag = sc.agent_hooks(shift, idx, cols, live0, M); B = w.reindex(idx, method="ffill").fillna(0.0)[cols]
        for r in ROWS:
            x = one(pof, hist, v221, v216, prep, opens, idx, cols, B, shift, r, "x", live0, live1, cap, ag); e, mn = np.array(x["eq"]), np.array(x["eq_min"]); pk = np.maximum.accumulate(np.concatenate([[1.], e]))[1:]; T.setdefault(r, []).append((round(100 * (e[-1] - 1), 1), round(100 * float(np.max(1 - np.minimum(e, mn) / pk)), 1)))
    for r, v in T.items(): print(f"{r:4s} mean of four clocks {np.mean([q[0] for q in v]):+.1f} % DD {np.mean([q[1] for q in v]):.1f} | by clock (total, DD)", v)


if __name__ == "__main__": unseen(*sys.argv[2:4]) if sys.argv[1] == "unseen" else (main if sys.argv[1] == "run" else score)(sys.argv[2])
