"""H1 / H2 of PLAN.md. vaults.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; d = pd.read_parquet(R / "data/raw/newsources2_20261224/vaults.parquet").dropna().sort_values(["addr", "t"]); T = lambda s: int(pd.Timestamp(s, tz="UTC").timestamp() * 1000); DAY = 86400000
lo, hi = (T("2024-01-01"), T("2025-10-01")) if sys.argv[1] == "sel" else (T("2025-10-01"), T("2026-12-20")); HLP = "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"; V = {}
for a, g in d.groupby("addr"):
    t, e, p = g.t.to_numpy(), g.equity.to_numpy(), g.pnl.to_numpy(); r = np.where(e[:-1] > 1000, np.diff(p) / np.maximum(e[:-1], 1), 0.); V[a] = (t, e, np.clip(r, -1, None), g.created.iloc[0], g.name.iloc[0])
print("vaults", len(V), "median gap between points, days", round(float(np.median(np.concatenate([np.diff(v[0]) for v in V.values()]))) / DAY, 1))
def fwd(a, x, y):
    """Return from the first point at or after x to the first point at or after y (last point if the vault ended)."""
    t, _, r, _, _ = V[a]; i = np.searchsorted(t, x); j = min(np.searchsorted(t, y), len(t) - 1); return float(np.prod(1 + r[i:j]) - 1) if i < j else 0.
def look(a, x):
    t, e, r, c, _ = V[a]; i = np.searchsorted(t, x, "right") - 1
    if i < 8 or e[i] < 1e5 or x - c < 120 * DAY or x - t[i] > 35 * DAY or a == HLP: return None
    j = np.searchsorted(t, x - 120 * DAY); q = r[j:i]
    return float(q.mean() / q.std() * (len(q) ** .5)) if len(q) >= 6 and q.std() > 0 else None
per = np.arange(lo, hi, 28 * DAY); out = []; pool = []; hl = []
for x in per:
    s = {a: z for a in V if (z := look(a, x)) is not None}; y = min(x + 28 * DAY, hi); ret = {a: fwd(a, x, y) for a in s}; ret = {a: q - .1 * max(q, 0) for a, q in ret.items()}; b = sorted(s, key=s.get, reverse=True)[:10]
    A = pd.Series(s).rank().corr(pd.Series(ret).rank()) if len(s) > 5 else np.nan; out.append((pd.Timestamp(x, unit="ms"), len(s), np.mean([ret[a] for a in b]), np.mean(list(ret.values())), A, min(ret[a] for a in b))); pool.append(np.array(list(ret.values()))); hl.append(fwd(HLP, x, y))
z = pd.DataFrame(out, columns="date eligible top10 all ic worst".split()); z["hlp"] = hl; print((z.set_index("date") * [1, 100, 100, 1, 100, 100]).round(2).to_string())
def st(x): e = (1 + x).cumprod(); return dict(mo=round(100 * (e.iloc[-1] ** (30.4 / 28 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 13 ** .5), 2), t=round(float(x.mean() / x.std() * len(x) ** .5), 2), dd_28d=round(100 * float((1 - e / e.cummax().clip(lower=1)).max()), 1), positive=round(float((x > 0).mean()), 2))
rng = np.random.default_rng(0); mc = np.array([[rng.choice(p, 10, replace=False).mean() if len(p) >= 10 else p.mean() for p in pool] for _ in range(1000)]).mean(axis=1)
print("H1", json.dumps(st(z.top10)), "| mean 28 d %", round(100 * z.top10.mean(), 2), "| random p50 / p95", np.round(100 * np.percentile(mc, [50, 95]), 2), "| IC", round(z.ic.mean(), 3)); print("all eligible", json.dumps(st(z["all"]))); print("H2 HLP", json.dumps(st(z.hlp)))
