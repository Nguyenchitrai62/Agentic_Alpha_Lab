"""Every input of CRASH rebuilt from raw candles that END at the minute before the fill, for random fills of three coins; and the label from candles after it."""
import re, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; src = (R / "research/diagnostics/rawnets/data_crash.py").read_text(encoding="utf-8"); ns = {"__file__": str(R / "research/diagnostics/rawnets/data_crash.py")}; exec(src[:src.index('btcm = load("BTCUSDT")')], ns); load, steps, five, G, K = (ns[k] for k in ("load", "steps", "five", "G", "K")); D = np.load(R / "artifacts/kaggle_crash/data/crash.npz"); b0 = int(G[0].timestamp()) // 60; names = [str(x) for x in D["names"]]; btc = load("BTCUSDT"); maj = {}
rng = np.random.default_rng(3); worst = {}
for s in ("SOLUSDT", "XRPUSDT", "ADAUSDT"):
    m = btc if s == "BTCUSDT" else load(s); ix = rng.choice(np.flatnonzero(D["coin"] == names.index(s)), 25, replace=False)
    for i in ix:
        E, I = int(D["fill"][i]) - b0, int(D["T"][i]) - b0; a0 = max(0, E - 12000); cut = lambda x: steps(x.iloc[a0:E]); A, B = cut(m), cut(btc); n = len(A); g = float(np.exp(D["tab"][i, 1])); sc = np.array([1 / (g / 240 ** .5)] * 2 + [1, 1], "float32"); q = np.concatenate([np.concatenate([five(x, n - 60, 36), x[n - 60:n]]) * sc for x in (A, B)], 1); d = np.abs(np.clip(q, -20, 20) - D["q"][i].astype("float32")).max(0)
        o = m["open"].to_numpy("float64")[:E]; op = o[I - 240 * 361:I + 1:240]; r = op[1:] / op[:-1] - 1; cl = m["close"].to_numpy("float64")[:E]; bc = btc["close"].to_numpy("float64")[:E]; o0 = o[I]; t = [K[D["rung"][i]], np.log(np.std(r[-360:], ddof=1)), None, np.log(o0 / o[I - 42 * 240]) / g / 6.5, (E - I) / 240, np.sin(2 * np.pi * G[E].hour / 24), np.cos(2 * np.pi * G[E].hour / 24), (cl[-1] / o0 - 1) / g, None, np.log(bc[-1] / bc[I]) / g] + [np.log(cl[-1] / cl[-1 - k]) / g for k in (5, 30, 1440)]
        for c, v in enumerate(d): worst[f"q{c}"] = max(worst.get(f"q{c}", 0), float(v))
        for c, v in enumerate(t):
            if v is not None and np.isfinite(v): worst[f"tab{c}"] = max(worst.get(f"tab{c}", 0), abs(float(v) - float(D["tab"][i, c])))
    if s != "BTCUSDT": del m
print("largest difference between stored inputs and inputs rebuilt from candles that stop before the fill:", {k: round(v, 4) for k, v in worst.items()})
