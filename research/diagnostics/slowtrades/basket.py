"""P1 of PLAN.md: python basket.py sel | conf"""
import io, sys, contextlib, json, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; mode = sys.argv[1]; src = (H / "stocks.py").read_text(encoding="utf-8"); sys.argv = ["stocks.py", "sel", "I1", "V1", "G1"]; ns = {"__file__": str(H / "stocks.py"), "__name__": "x"}
with contextlib.redirect_stdout(io.StringIO()): exec(src.replace("range(1000)", "range(2)").replace("range(200)", "range(2)"), ns)
cl = ns["cl"]; parts = dict(ns["res"]); L = []
for a, b in (("TQQQ", "SQQQ"), ("SOXL", "SOXS")):
    q = cl[[a, b]].dropna(); w = np.array([.5, .5]); r = q.pct_change().fillna(0).to_numpy(); wk = q.index.isocalendar().week.to_numpy(); o = []
    for i in range(len(q)):
        p = -(w * r[i]).sum(); c = 0; w = w * (1 + r[i])
        if i + 1 < len(q) and wk[i + 1] != wk[i]: c = np.abs(w - .5).sum() * 5.5e-4; w = np.array([.5, .5])
        o.append(p - c)
    L.append(pd.Series(o, q.index))
parts["L1"] = pd.concat(L, axis=1).mean(axis=1); P = pd.DataFrame(parts).fillna(0); S = P.loc["2012":"2023"]; k = 1 / S.std(); z = (P * k).mean(axis=1); z = z * (.08 / 252 ** .5) / z.loc["2012":"2023"].std()
def st(x, n=252): e = (1 + x).cumprod(); y = 100 * x.groupby(x.index.year).sum(); return dict(mo=round(100 * (e.iloc[-1] ** (n / 12 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * n ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1), years={int(a): round(b, 1) for a, b in y.items()})
print("scale of each row", (k * (.08 / 252 ** .5) / (P * k).mean(axis=1).loc["2012":"2023"].std() / 4).round(2).to_dict()); print("selection 2012-2023", json.dumps(st(z.loc["2012":"2023"])))
if mode == "conf":
    print("A 2024-2025", json.dumps(st(z.loc["2024":"2025"]))); print("B 2026", json.dumps(st(z.loc["2026-01-01":"2026-12-22"])))
    sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend")); import model as m
    g = m.g2(); g.index = g.index.tz_convert("UTC").tz_localize(None).normalize(); g = g.groupby(level=0).sum(); J = pd.DataFrame({"g2": g}).loc["2024-01-01":"2026-09-23"]; J["b"] = z.reindex(J.index).fillna(0)
    print("C G2 alone", json.dumps(st(J.g2, 365))); print("C G2 + basket", json.dumps(st(J.g2 + J.b, 365)), "corr", round(float(J.resample("W").sum().corr().iloc[0, 1]), 2)); print("rows, for the record only (Sharpe 2024-2026):", {c: round(float(P[c].loc["2024":].mean() / P[c].loc["2024":].std() * 252 ** .5), 2) for c in P})
