"""PLAN.md: oc_levfrontier's audited carry overlay on the realistic runs of the networks."""
import json, pickle, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; P = ROOT / "research/tournament/oc_levfrontier/analyze_levfrontier.py"; s = P.read_text(encoding="utf-8")
def cut(a, b, new):
    global s
    i, j = s.index(a), s.index(b, s.index(a)); s = s[:i] + new + s[j:]
A = pickle.loads((ROOT / "research/diagnostics/rawnets/runs_last.pkl").read_bytes()); B = pickle.loads((ROOT / "research/diagnostics/realcombo/runs_last.pkl").read_bytes()); LEGS = {}
for d in range(5):
    for n, src, k in (("G2", B, "G2"), ("K12C", A, "K12C"), ("K12S", A, "SEQ"), ("G2S", A, "G2S"), ("K12S2", A, "SEQ2"), ("G2S2", A, "G2S2")): LEGS[f"{n}#{d}"] = {q: src[q][f"{k}#{d}"]["run"] for q in range(4)}
cut("    # ---- BOT legs (frozen caches + 6 new) ----", "    # ---- carry trades (verbatim", "    legs = LEGS\n    wins_src = {}\n\n"); cut("    LABELS = {", "    rows = {}\n", ""); s = s.replace("bot, venue, kd, overlay = LABELS[leg]", 'bot, venue, kd, overlay = leg, "binance", 0, ""')
i = s.index("            rows[key] = {"); j = s.index("\n            }\n", i) + len("\n            }\n"); s = s[:i] + '            rows[key] = {"years": years, "R5y": R5, "full": full["full"], "boot": boot}\n' + s[j:]; k = s.index("\n", s.index('"boot": boot}')); s = s[:k] + "\n    return rows\n\n\n"
ns = {"__file__": str(P), "__name__": "lev", "LEGS": LEGS}; exec(compile(s, "lev_fullstack", "exec"), ns); rows = ns["main"](); out = {}
for n in ("G2", "K12C", "K12S", "K12S2", "G2S", "G2S2"):
    for c in ("", "_carry"):
        r = [rows[f"{n}#{d}{c}"] for d in range(5)]; y = np.array([[q["R"] for q in x["years"]] for x in r]).mean(0); dd = np.array([max(q["DD"] for q in x["years"]) for x in r]).mean(); b = {k: round(float(np.mean([x["boot"][k] for x in r])), 1) for k in r[0]["boot"]}; dev = (np.prod(1 + y[:4] / 100) ** .25 - 1) * 100
        out[n + c] = dict(years=y.round(2).tolist(), dev4=round(dev, 2), last=round(y[4], 2), five=round(float(np.mean([x["R5y"] for x in r])), 2), worst=round(y.min(), 2), dd_year=round(dd, 1), dd_full=round(float(np.mean([x["full"] for x in r])), 1), **b); print(n + c, out[n + c], flush=True)
(H / "result.json").write_text(json.dumps(out, indent=1))
