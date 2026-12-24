"""ticksize.py dev | final ROW   (PLAN.md)"""
import importlib.util, json, pickle, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location("ordstyle", H.parent / "ordstyle/ordstyle.py"); o = importlib.util.module_from_spec(s); s.loader.exec_module(o)
Y, T0, S = o.Y, o.T0, o.S
def tickets(M, clock, sizer):
    n = max(len(v[0]) for v in M.values()); path = np.zeros(n // 60 + 2); tr = []; rest = {}
    for s, (op, h, l, c) in M.items():
        g = np.arange(clock * 60, len(op) - 1, 240); sg = pd.Series(op[g]).pct_change().rolling(360, min_periods=120).std().shift(1).to_numpy()
        for k, a in enumerate(g):
            if k % 6 == 5 or not np.isfinite(sg[k]) or a + 240 >= len(op): continue            # the bar at 20 + clock UTC is slept through
            e, p = sg[k], op[a]; sl = p * (1 - 11.5 * e)
            if sl <= .05 * p: continue
            en = [p * (1 - 3 * e), p * (1 - 4 * e)]; W = sizer(s, a, en, sl)
            if W is None: continue
            rest[a] = rest.get(a, 0) + sum(W)
            x = o.ticket(op, h, l, c, a, a + 239, a + 240, list(zip(en, W)), [(p * (1 - 2 * e), W[0] / en[0]), (p * (1 - e), W[1] / en[1])], sl, path)
            if x: tr.append((s, a, *x))
    t = pd.DataFrame(tr, columns=["s", "a", "pnl", "end", "W", "kind"]); t["t"] = T0 + pd.to_timedelta(t.a, unit="min")
    return pd.Series(path, pd.date_range(T0, periods=len(path), freq="h")), t, pd.Series({T0 + pd.Timedelta(minutes=int(a)): v for a, v in rest.items()}).sort_index()
def sizers(clock):
    b = pickle.loads((H / f"bars_{clock}.pkl").read_bytes()); B = b["bars"]; tab = pd.read_parquet(o.R / f"research/parallel/rounds/parallel-20260906-r2/v376/tables_hidden/r2_table_s{clock}.parquet"); rm = b["rmap"]
    ag = {(t, s, r): z for t, s, r, z in zip(tab["T"], tab["sym"], tab["rung"], tab["size"])}; base = dict(zip(B.index, B.scale * B.gov * b["const"])); tgt = {s: dict(zip(B.index, B[s])) for s in S}; al = b["align"] or (1., 1.)
    at = lambda a: T0 + pd.Timedelta(minutes=int(a)); lean = lambda s, t: al[0] if tgt[s].get(t, 0) > 0 else al[1]; risk = lambda en, sl: [.007 / ((x - sl) / x + .02) for x in en]
    def P(s, a, en, sl):
        t = at(a); return None if t not in base else [base[t] * lean(s, t) * ag.get((t, s, rm.get(r, r)), 1.) for r in (0, 1)]
    def Rk(s, a, en, sl): return risk(en, sl) if at(a) in base else None
    def L(s, a, en, sl): t = at(a); return [lean(s, t) * x for x in risk(en, sl)] if t in base else None
    return dict(P=P, R=Rk, L=L), b
def ret(e): return e.eq.resample("h").last().ffill().pct_change().fillna(0) if hasattr(e.eq, "resample") else e["eq"].resample("h").last().ffill().pct_change().fillna(0)
if __name__ == "__main__":
    dev = sys.argv[1] == "dev"; M = {s: o.minutes(s) for s in S}; lim = Y[4] if dev else Y[5]; M = {s: tuple(x[:int((lim - T0).total_seconds() // 60)] for x in v) for s, v in M.items()}
    rows = ("P", "R", "L") if dev else tuple(dict.fromkeys(("P", sys.argv[2]))); D = {r: [] for r in rows}; BK, FL = [], []
    for c in range(4):
        z, b = sizers(c); BK.append(ret(b["book"])); FL.append(ret(b["full"]))
        for r in rows: D[r].append(tickets(M, c, z[r]))
        print("clock", c, {r: len(D[r][-1][1]) for r in rows}, "const", round(b["const"], 4), "align", b["align"], b["rungs"], b["rmap"], flush=True)
    cut, st = o.cut, o.st; A, E = Y[0], Y[4]; mean = lambda q: pd.concat(q, axis=1).fillna(0).mean(axis=1); res = {}
    yrs = lambda x, n: [st(cut(x, Y[i], Y[i + 1]))["mo"] for i in range(n)]
    P0 = {} if dev else json.loads((H / "result_dev.json").read_text()); ref = st(cut(mean([q[0] for q in D["P"]]), A, E))["dd"]; print("dips of P alone:", st(cut(mean([q[0] for q in D["P"]]), A, E)))
    for r in ("REF", "BOOK", *rows):
        if r in ("REF", "BOOK"): parts = FL if r == "REF" else BK; f = 1.
        else: f = 1. if r == "P" else (o.to_dd(cut(mean([q[0] for q in D[r]]), A, E), ref) if dev else P0[r]["f"]); parts = [BK[c].add(f * D[r][c][0], fill_value=0) for c in range(4)]
        x = mean(parts); k = o.to_dd(cut(x, A, E), 15) if dev else P0[r]["k"]; v = dict(f=f, k=k, raw=st(cut(x, A, E)), mix=st(cut(k * x, A, E)), years=yrs(k * x, 4), clock_dd=[st(cut(k * q, A, E))["dd"] for q in parts], clock_mo=[st(cut(k * q, A, E))["mo"] for q in parts])
        if r in D:
            t = pd.concat([q[1] for q in D[r]]); t = t[(t.t >= A) & (t.t < E)]; w = pd.concat([q[2] for q in D[r]]); w = w[w.index >= A] * f * k; v |= dict(alone=st(cut(f * mean([q[0] for q in D[r]]), A, E)), win=round(float((t.pnl > 0).mean()), 3), rest_mean=round(float(w.mean()), 2), rest_p95=round(float(w.quantile(.95)), 2), rest_max=round(float(w.max()), 2))
        if not dev: v["last"] = st(cut(k * x, Y[4], Y[5])); v["last_clock_dd"] = [st(cut(k * q, Y[4], Y[5]))["dd"] for q in parts]; v["last_clock_mo"] = [st(cut(k * q, Y[4], Y[5]))["mo"] for q in parts]
        res[r] = v; print(r, json.dumps(v), flush=True)
    (H / f"result_{sys.argv[1]}.json").write_text(json.dumps(res, indent=1))
