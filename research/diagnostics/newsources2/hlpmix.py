"""Descriptive, after H2 passed: HLP beside G2 on separate capital (HLP money cannot be margin elsewhere). Weekly points. Not a selection of a weight."""
import sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend")); import model as m
d = pd.read_parquet(H.parents[2] / "data/raw/newsources2_20261224/vaults.parquet"); h = d[d.addr == "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"].sort_values("t"); t = pd.to_datetime(h.t, unit="ms", utc=True).to_numpy(); r = (h.pnl.diff() / h.equity.shift(1)).to_numpy()
g = m.g2(); g.index = g.index.tz_convert("UTC"); print("G2 daily series", g.index[0].date(), "..", g.index[-1].date()); rows = []
for i in range(1, len(t)):
    a, b = t[i - 1], t[i]
    if a >= g.index[0] and b <= g.index[-1] and a >= pd.Timestamp("2024-01-01", tz="UTC"): x = g[(g.index > a) & (g.index <= b)]; rows.append((b, r[i], float((1 + x).prod() - 1), (b - a).days))
z = pd.DataFrame(rows, columns=["t", "hlp", "g2", "n"]).set_index("t"); yrs = z.n.sum() / 365.25
def st(x): e = (1 + x).cumprod(); return f"{100 * (e.iloc[-1] ** (1 / yrs / 12) - 1):6.2f} %/mo  Sharpe {x.mean() / x.std() * (len(x) / yrs) ** .5:5.2f}  DD on the points {100 * float((1 - e / e.cummax()).max()):5.1f}"
for nm, w in (("all from 2024", z), ("2025-10 on", z[z.index >= "2025-10-01"]), ("2025-10 on without the two best intervals of HLP", z[z.index >= "2025-10-01"].sort_values("hlp").iloc[:-2].sort_index())):
    yrs = w.n.sum() / 365.25; print("==", nm, len(w))
    for f in (0, .25, .5, 1): print(f"  HLP share {f:4.2f}", st(f * w.hlp + (1 - f) * w.g2))
print("HLP in G2's ten worst intervals, %:", (100 * z.nsmallest(10, "g2")[["g2", "hlp"]]).round(1).to_numpy().tolist())
