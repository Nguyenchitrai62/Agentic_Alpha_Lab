"""Same simulator, same M5 plan sizes: old exits (each bid its own agent TP and -8 sigma stop) against the ticket; and against the engine's own dips. Selection years."""
import importlib.util, json, pickle, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location("ts", H / "ticksize.py"); t = importlib.util.module_from_spec(s); s.loader.exec_module(t); o = t.o; Y, S, T0 = o.Y, o.S, o.T0
M = {s: tuple(x[:int((Y[4] - T0).total_seconds() // 60)] for x in o.minutes(s)) for s in S}; cut, st = o.cut, o.st; mean = lambda q: pd.concat(q, axis=1).fillna(0).mean(axis=1)
def old(clock, sizer, tp_of, m_sl):
    n = max(len(v[0]) for v in M.values()); path = np.zeros(n // 60 + 2); tr = []
    for s, (op, h, l, c) in M.items():
        g = np.arange(clock * 60, len(op) - 1, 240); sg = pd.Series(op[g]).pct_change().rolling(360, min_periods=120).std().shift(1).to_numpy()
        for k, a in enumerate(g):
            if k % 6 == 5 or not np.isfinite(sg[k]) or a + 240 >= len(op): continue
            e, p = sg[k], op[a]; en = [p * (1 - 3 * e), p * (1 - 4 * e)]; W = sizer(s, a, en, p * (1 - 11.5 * e))
            if W is None: continue
            for r in (0, 1):
                x = o.ticket(op, h, l, c, a, a + 239, a + 240, [(en[r], W[r])], [(en[r] * (1 + tp_of(s, a, r) * e), W[r] / en[r])], en[r] * (1 - m_sl * e), path)
                if x: tr.append((s, a, r, *x))
    return pd.Series(path, pd.date_range(T0, periods=len(path), freq="h")), pd.DataFrame(tr, columns=["s", "a", "r", "pnl", "end", "W", "kind"])
q = {k: [] for k in ("engine_full", "book", "engine_dips", "old", "ticket", "old_tp1", "ticket_sl8")}
for c in range(4):
    z, b = t.sizers(c); tab = pd.read_parquet(o.R / f"research/parallel/rounds/parallel-20260906-r2/v376/tables_hidden/r2_table_s{c}.parquet"); tp = {(a, s, r): v for a, s, r, v in zip(tab["T"], tab["sym"], tab["rung"], tab["tp"])}; rm = b["rmap"]
    f = lambda s, a, r: tp.get((T0 + pd.Timedelta(minutes=int(a)), s, rm[r]), 1.)
    F, B = t.ret(b["full"]), t.ret(b["book"]); q["engine_full"].append(F); q["book"].append(B); q["engine_dips"].append(F.sub(B, fill_value=0))
    x, tr = old(c, z["P"], f, 8.); q["old"].append(x); q["old_tp1"].append(old(c, z["P"], lambda *a: 1., 8.)[0]); q["ticket"].append(t.tickets(M, c, z["P"])[0])
    print(c, "old fills", len(tr), "mean W", round(tr.W.mean(), 3), "max", round(tr.W.max(), 2), "win", round((tr.pnl > 0).mean(), 3), flush=True)
del q["ticket_sl8"]; h4 = lambda x: x.resample("4h", closed="right", label="right").sum(); B = mean(q["book"])
for k, v in q.items():
    x = h4(cut(mean(v), Y[0], Y[4])); r = dict(alone=st4(x) if False else None); e = (1 + x).cumprod(); dd = 100 * float((1 - e / e.cummax()).max()); mo = 100 * (e.iloc[-1] ** (1 / 48) - 1); w = x.nsmallest(4).round(3)
    print(f"{k:12s} mo {mo:5.2f} dd {dd:5.1f}  yearly sum % {[round(100 * float(cut(x, Y[i], Y[i + 1]).sum()), 1) for i in range(4)]} worst {[(str(i)[:16], float(y)) for i, y in w.items()]}")
print("corr engine dips / old", round(h4(mean(q["engine_dips"])).corr(h4(mean(q["old"]))), 3))
