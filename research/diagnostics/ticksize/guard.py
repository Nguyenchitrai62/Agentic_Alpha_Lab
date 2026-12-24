"""guard.py dev | final ROW   (PLAN.md, step 2)"""
import importlib.util, json, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location("ts", H / "ticksize.py"); t = importlib.util.module_from_spec(s); s.loader.exec_module(t); o = t.o; Y, S, T0 = o.Y, o.S, o.T0
def dips(M, clock, sizer, tp_of, ticket, cap):
    n = max(len(v[0]) for v in M.values()); path = np.zeros(n // 60 + 2); G = np.arange(clock * 60, n - 1, 240); plan = {}
    for s, (op, h, l, c) in M.items():
        g = G[G < len(op) - 1]; sg = pd.Series(op[g]).pct_change().rolling(360, min_periods=120).std().shift(1).to_numpy()
        for k, a in enumerate(g):
            if k % 6 == 5 or not np.isfinite(sg[k]) or a + 240 >= len(op): continue
            e, p = sg[k], op[a]; en = [p * (1 - 3 * e), p * (1 - 4 * e)]; sl = [p * (1 - 11.5 * e)] * 2 if ticket else [x * (1 - 8 * e) for x in en]
            if min(sl) <= .05 * p: continue
            W = sizer(s, a, en, p * (1 - 11.5 * e))
            if W is not None: plan.setdefault(a, []).append((s, p, e, en, sl, W, sum(w * ((x - y) / x + .02) for w, x, y in zip(W, en, sl))))
    tr, rest = [], {}
    for a, z in plan.items():
        q = min(1., cap / sum(x[6] for x in z)) if cap else 1.; rest[T0 + pd.Timedelta(minutes=int(a))] = (q * sum(sum(x[5]) for x in z), q * sum(x[6] for x in z), q)
        for s, p, e, en, sl, W, _ in z:
            W = [q * w for w in W]; tp = [p * (1 - 2 * e), p * (1 - e)] if ticket else [en[r] * (1 + tp_of(s, a, r) * e) for r in (0, 1)]; f = [(list(zip(en, W)), [(x, w / y) for x, w, y in zip(tp, W, en)], sl[0])] if ticket else [([(en[r], W[r])], [(tp[r], W[r] / en[r])], sl[r]) for r in (0, 1)]
            for E, P, L in f:
                x = o.ticket(*M[s], a, a + 239, a + 240, E, P, L, path)
                if x: tr.append((s, a, *x))
    d = pd.DataFrame(tr, columns=["s", "a", "pnl", "end", "W", "kind"]); d["t"] = T0 + pd.to_timedelta(d.a, unit="min")
    return pd.Series(path, pd.date_range(T0 + pd.Timedelta(hours=1), periods=len(path), freq="h")), d, pd.DataFrame.from_dict(rest, orient="index", columns=["gross", "risk", "q"]).sort_index()
mean = lambda q: pd.concat(q, axis=1).fillna(0).mean(axis=1); h4 = lambda x: x.resample("4h", closed="right", label="right").sum(); cut = o.cut
def st(x, months): e = (1 + x).cumprod(); return dict(mo=round(100 * (e.iloc[-1] ** (1 / months) - 1), 2), dd=round(100 * float((1 - e / e.cummax().clip(lower=1)).max()), 1))
def to15(x):
    a, b = 0., 6.
    for _ in range(40): k = (a + b) / 2; e = (1 + k * x).cumprod(); a, b = (k, b) if (1 - e / e.cummax().clip(lower=1)).max() < .15 else (a, k)
    return a
if __name__ == "__main__":
    dev = sys.argv[1] == "dev"; lim = Y[4] if dev else Y[5]; M = {s: tuple(x[:int((lim - T0).total_seconds() // 60)] for x in o.minutes(s)) for s in S}
    spec = dict(O=(False, None), P=(True, None), O26=(False, .26), T26=(True, .26)); rows = tuple(spec) if dev else tuple(dict.fromkeys(("P", *sys.argv[2:]))); D = {r: [] for r in rows}; BK, FL, res = [], [], {}
    for c in range(4):
        z, b = t.sizers(c); BK.append(t.ret(b["book"])); FL.append(t.ret(b["full"])); tab = pd.read_parquet(o.R / f"research/parallel/rounds/parallel-20260906-r2/v376/tables_hidden/r2_table_s{c}.parquet"); tp = {(a, s, r): v for a, s, r, v in zip(tab["T"], tab["sym"], tab["rung"], tab["tp"])}; rm = b["rmap"]
        for r in rows: D[r].append(dips(M, c, z["P"], lambda s, a, i: tp.get((T0 + pd.Timedelta(minutes=int(a)), s, rm[i]), 1.), *spec[r]))
    old = {} if dev else json.loads((H / "guard_dev.json").read_text())
    for r in ("REF", "BOOK", *rows):
        parts = FL if r == "REF" else BK if r == "BOOK" else [BK[c].add(D[r][c][0], fill_value=0) for c in range(4)]; x = h4(mean(parts)); d = cut(x, Y[0], Y[4]); k = to15(d) if dev else old[r]["k"]; P4 = [h4(q) for q in parts]
        v = dict(k=round(k, 4), raw=st(d, 48), mix=st(k * d, 48), years=[st(cut(k * x, Y[i], Y[i + 1]), 12)["mo"] for i in range(4)], clocks=[tuple(st(cut(k * q, Y[0], Y[4]), 48).values()) for q in P4])
        if r in D:
            w = pd.concat([q[2] for q in D[r]]); w = cut(w, Y[0], Y[4]); u = pd.concat([q[1] for q in D[r]]); u = u[(u.t >= Y[0]) & (u.t < Y[4])]
            v |= dict(dips=st(cut(h4(mean([q[0] for q in D[r]])), Y[0], Y[4]), 48), win=round(float((u.pnl > 0).mean()), 3), gross_mean_p95_max=[round(k * float(f), 2) for f in (w.gross.mean(), w.gross.quantile(.95), w.gross.max())], risk_max=round(k * float(w.risk.max()), 2), cut_share=round(float((w.q < 1).mean()), 2))
        if not dev: y = cut(x, Y[4], Y[5]); v["last_raw"] = st(y, 12); v["last"] = st(k * y, 12); v["last_clocks"] = [tuple(st(cut(k * q, Y[4], Y[5]), 12).values()) for q in P4]
        res[r] = v; print(r, json.dumps(v), flush=True)
    (H / f"guard_{sys.argv[1]}.json").write_text(json.dumps(res, indent=1))
