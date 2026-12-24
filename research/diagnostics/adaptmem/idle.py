"""What yield on idle margin adds to K12C and G2 (realistic runs of realcombo, no noise-free row: mean over the five draws). Assumptions, not a back-test of the yield:
a share u of the equity sits in a yield-bearing dollar token inside the margin account at 4 % a year (Bybit showed 5.25-7 % for USDe during 2026); on 2025-10-10 21:00-22:00 UTC it is marked 5 % lower for one hour (USDe on Bybit that night), and once more at the worst drawdown of the path."""
import importlib.util, pickle, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; s = importlib.util.spec_from_file_location("rm", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm)
R = pickle.loads((ROOT / "research/diagnostics/realcombo/runs_last.pkl").read_bytes()); U = lambda t: pd.Timestamp(t, tz="UTC")
for row in ("G2", "K12C"):
    for u in (0., .3, .5, .8):
        o = []
        for d in range(5):
            z = [rm.v388.hourly(R[k][f"{row}#{d}"]["run"], U("2021-09-24 04:00"), rm.v388.Y1) for k in range(4)]; e, m = sum(x[0] for x in z) / 4, sum(x[1] for x in z) / 4; h = np.arange(len(e)); g = np.exp(u * .04 * h / 8760); e2, m2 = e * g, m * g; x = (e2.index >= U("2025-10-10 21:00")) & (e2.index <= U("2025-10-10 22:00")); m2 = m2.where(~x, m2 * (1 - .05 * u))
            pk = e2.cummax(); dd = 1 - m2 / pk; w = 1 - (1 - dd.max()) * (1 - .05 * u); o.append((100 * (float(e2.iloc[-1] / e2.iloc[0]) ** (1 / 60) - 1), 100 * dd.max(), 100 * w))
        print(row, f"share {u:.0%}: %/month over 5 years {np.mean([q[0] for q in o]):.2f}, full-path DD {np.mean([q[1] for q in o]):.1f}, DD if the token slips 5 % at the worst moment {np.mean([q[2] for q in o]):.1f}")
