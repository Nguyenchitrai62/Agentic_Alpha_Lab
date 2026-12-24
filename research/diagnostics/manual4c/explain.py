"""Why does M5 as a person trades it (+7.8 % on clock 0) differ from the plan replay (-13.2 %) on the 75 unseen days? One change at a time."""
import re, sys
from pathlib import Path
src = (Path(__file__).parent / "run.py").read_text(encoding="utf-8"); P = Path(__file__).parent / "run.py"
V = {"as traded": [], "no sleep": ["night"], "no cut": ["cut"], "5 min": ["fast"], "none of them (= plan)": ["night", "cut", "fast"]}
def variant(f):
    s = src
    if "night" in f: s = s.replace("night = (20 + shift) % 24", "night = -1")
    if "cut" in f: s = s.replace("min(1., .26 / tot) if tot > 0 else 1.", "1.")
    if "fast" in f: s = s.replace("win_start=15", "win_start=5")
    return s.replace("for shift in range(4):\n        pof", "for shift in (0,):\n        pof").replace("for r in ROWS:\n            x = one", "for r in ('M5', 'M5h'):\n            x = one")
for n, f in V.items(): g = {"__name__": "x", "__file__": str(P)}; exec(compile(variant(f), str(P), "exec"), g); print("==", n, flush=True); g["unseen"]()
