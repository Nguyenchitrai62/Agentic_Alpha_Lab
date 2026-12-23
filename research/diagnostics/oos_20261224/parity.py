"""Replayed member rows vs the rows the live system logged (shadow.jsonl), research units (perp + spot) / (0.8 scale)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).parent; S = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
def std(r): return np.array([(r["perp_weight"].get(s, 0.) + r["spot_weight"].get(s, 0.)) / (.8 * float(r["portfolio_scale"])) for s in S])
log = {}
for l in open(H.parents[2] / "artifacts/research/advisor_shadow/shadow.jsonl", encoding="utf8"):
    try: r = json.loads(l)
    except ValueError: continue
    if "perp_weight" in r and not r.get("error"): log.setdefault((r["candidate"], str(pd.Timestamp(r["decision_bar_close"]))), r)
for c in ("v285_CB", "v240_O1"):
    rec = {}
    for p in H.glob(f"members_{c}_*.jsonl"):
        for l in p.read_text().splitlines(): r = json.loads(l); rec[str(pd.Timestamp(r["decision_bar_close"]))] = r
    for mode in ("prospective", "backfill"):
        k = [t for t in rec if log.get((c, t), {}).get("mode") == mode]
        if not k: print(c, mode, "no overlap"); continue
        a, b = np.array([std(rec[t]) for t in k]), np.array([std(log[(c, t)]) for t in k]); d = np.abs(a - b)
        print(c, mode, "rows", len(k), "mean|diff| %.4f max %.4f mean|w| %.4f corr %.5f" % (d.mean(), d.max(), np.abs(b).mean(), np.corrcoef(a.ravel(), b.ravel())[0, 1]), "worst", k[int(d.max(1).argmax())][:16])
