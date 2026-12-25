"""PLAN.md, check 3: the table of states built once from everything and once from sources cut off at a random moment X (candles only when closed, stamps up to X) must agree in the row of X."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; src = (Path(__file__).parent / "state.py").read_text(encoding="utf-8"); src = src[:src.index("# A\n")].replace("Path(__file__).resolve()", f"Path(r'{Path(__file__).resolve().parent / 'state.py'}')"); rp, nl = pd.read_parquet, np.load; full = {}; exec(compile(src, "state", "exec"), full); rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 0); bad = {}
for X in pd.to_datetime(np.sort(rng.integers(int(pd.Timestamp("2021-10-01").timestamp()) // 3600, int(pd.Timestamp("2025-09-20").timestamp()) // 3600, 8)) * 3600, unit="s", utc=True):
    def cut(p, columns=None, **k):
        n = Path(p).name; d = rp(p, columns=columns, **k); ts = lambda c: pd.to_datetime(d[c], utc=True)
        if "dvol" in n: return d[ts("avail_utc") <= X]
        if "metrics" in n: return d[ts("create_time") <= X]
        if "premium_1m" in n: return d[ts("open_time") + pd.Timedelta("1min") <= X]
        if "funding" in n: return d[ts("calc_time" if "calc_time" in d else "fundingTime") <= X]
        if "_1h" in n and "open_time" in d: return d[ts("open_time") + pd.Timedelta("1h") <= X]
        if "margin" in n: return d[pd.to_datetime(d.index, utc=True) <= X]
        raise RuntimeError(n)
    def cutnp(p, *a, **k):
        z = {q: v for q, v in nl(p, *a, **k).items() if q not in ("dir", "neu")}; m = int(X.timestamp()) // 60; w = z["T"] <= m; z = {q: (v[w] if v.ndim and len(v) == len(w) else v) for q, v in z.items()}; z["ret"] = np.where(z["T"] + 240 <= m, z["ret"], np.nan); return z
    pd.read_parquet, np.load = cut, cutnp; ns = {}
    try: exec(compile(src, "state_cut", "exec"), ns)
    finally: pd.read_parquet, np.load = rp, nl
    i = int(X.timestamp()) // 3600 - full["h0"]; a, b = full["MV"][i], ns["MV"][i]; w = [(c, round(float(x), 4), round(float(y), 4)) for c, x, y in zip(full["mc"], a, b) if not (np.isnan(x) and np.isnan(y)) and not np.isclose(x, y, rtol=1e-3, atol=1e-4)]
    f = [(s, full["FC"][s][i].round(4).tolist(), ns["FC"][s][i].round(4).tolist()) for s in full["FC"] if not np.allclose(full["FC"][s][i], ns["FC"][s][i], equal_nan=True, rtol=1e-3, atol=1e-4)]; print(X, "market inputs that differ:", w, "| funding:", f[:2], flush=True)
    for c, *_ in w: bad[c] = bad.get(c, 0) + 1
print("DIFFER", bad)
