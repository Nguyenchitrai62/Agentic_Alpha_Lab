"""C1 and L1 of PLAN.md. carry.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; A = R / "data/raw/newsources_20261224"; O = R / "data/raw/newsources2_20261224"; sel = sys.argv[1] == "sel"
def st(x, n): e = (1 + x).cumprod(); y = x.groupby(x.index.year).sum() * 100; return json.dumps(dict(mo=round(100 * (e.iloc[-1] ** (n / 12 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * n ** .5), 2), t=round(float(x.mean() / x.std() * len(x) ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 2), years={int(a): round(b, 1) for a, b in y.items()}))
p = {s: pd.read_parquet(R / f"data/raw/um_all_20261224/{s}_4h.parquet").drop_duplicates("open_time").set_index("open_time").open.astype(float) for s in ("XAUUSDT", "PAXGUSDT")}; P = pd.DataFrame(p).dropna(); f = pd.read_parquet(O / "gold_funding.parquet"); f["t"] = f.t.dt.round("h"); F = f.pivot_table(index="t", columns="s", values="rate")[["XAUUSDT", "PAXGUSDT"]].fillna(0)
d = P.resample("D").first().dropna(); fd = F.groupby((F.index - pd.Timedelta(seconds=1)).floor("D")).sum().reindex(d.index).fillna(0); r = d.shift(-1) / d - 1; g = pd.DataFrame(dict(price=r.PAXGUSDT - r.XAUUSDT, fund=fd.XAUUSDT - fd.PAXGUSDT)).dropna(); h = len(g) // 2; g = g.iloc[:h] if sel else g.iloc[h:]
x = g.sum(axis=1) - 2 * .00055 * 2 / len(g) * (1 + len(g) / 30 * .05); print("C1 (return on the notional of one leg)", st(x, 365)); print("  per year %:", {k: round(float(v) * 36500, 1) for k, v in g.mean().items()}, {k: round(float(v) * 36500, 1) for k, v in fd.reindex(g.index).mean().items()}, "days", len(g))
y = pd.read_parquet(A / "yahoo.parquet"); y["day"] = y.date.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None); Y = y.drop_duplicates(["s", "day"]).pivot(index="day", columns="s", values="adj"); res = []
for a, b in (("TQQQ", "SQQQ"), ("SOXL", "SOXS"), ("UPRO", "SPXU")):
    q = Y[[a, b]].dropna(); q = q.loc["2011":"2023"] if sel else q.loc["2024":"2025"]; w = np.array([.5, .5]); o = []; ret = q.pct_change().fillna(0).to_numpy(); wk = q.index.isocalendar().week.to_numpy(); eq = 1.
    for i in range(len(q)):
        pn = -(w * ret[i]).sum(); c = 0; w = w * (1 + ret[i])
        if i + 1 < len(q) and wk[i + 1] != wk[i]: c = np.abs(w - .5).sum() * 5.5e-4; w = np.array([.5, .5])
        o.append(pn - c)
    res.append(pd.Series(o, q.index)); print("L1", a, b, st(res[-1], 252))
print("L1 all three", st(pd.concat(res, axis=1).mean(axis=1), 252))
