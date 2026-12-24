"""PLAN.md: result of M5 trades by confidence at the decision, taken from the replay's own event log (order size when the position was opened; agent size of each dip bid). One clock; the last year is printed only, it decides nothing."""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P = Path(__file__).parent / "m5_events.pkl"; hist = load("histd", ROOT / "backend/history_tm.py")
if not P.exists(): P.write_bytes(pickle.dumps(hist.simulate("v367")[1]))
ev = pickle.loads(P.read_bytes()); yr = lambda t: min(4, max(0, (pd.Timestamp(t) - pd.Timestamp("2021-09-24", tz="UTC")).days // 365))
if len(sys.argv) > 1:
    seen = {}
    for e in ev: seen.setdefault(e["kind"], e)
    for k, e in seen.items(): print(k, sum(x["kind"] == k for x in ev), str(e).encode("ascii", "replace").decode())
    raise SystemExit
O = {k: i for i, k in enumerate(("entry_t",))}; rows = []; first = {}
fills = [e for e in ev if e["kind"] == "book_fill"]
for o in hist.build_orders(ev):
    if o[1] == "book" and o[13] is not None: first[(o[0], o[4])] = o
for e in fills:
    o = first.get((e["symbol"], hist._ms(e["t"])))
    if o: rows.append((yr(e["t"]), abs(e["weight"]) / .75, o[13]))
k = pd.DataFrame(rows, columns=["y", "w", "ret"]); print("trend trades", len(k), "of", len(fills), "| opening size, share of equity before x0.75: min", round(k.w.min(), 3), "quantiles", k.w.quantile([.2, .5, .8, .95]).round(3).tolist())
def table(x, key, order):
    for g_ in order:
        g = x[x[key] == g_]; print("  ", g_, "| n", len(g), "| win %", round(100 * float((g.ret > 0).mean()), 1), "| avg %", round(g.ret.mean(), 2), "| by year", [round(g[g.y == y].ret.mean(), 2) for y in range(5)], "n", [int((g.y == y).sum()) for y in range(5)])
k["g"] = pd.cut(k.w, [0, .1, .2, 9], labels=["5-10 %", "10-20 %", "> 20 %"]).astype(str); table(k[k.y < 4], "g", ["5-10 %", "10-20 %", "> 20 %"]); print("  incl. last year"); table(k, "g", ["5-10 %", "10-20 %", "> 20 %"])
share = k[k.y < 4].assign(p=lambda x: x.w * x.ret); print("share of the summed profit (size x result) 5-10 / 10-20 / > 20 %:", [round(float(share[share.g == q].p.sum() / share.p.sum()), 2) for q in ("5-10 %", "10-20 %", "> 20 %")]); T = pd.read_parquet(hist.R2_TABLE); L = dict(zip(zip(pd.to_datetime(T["T"], utc=True), T["sym"], T["rung"].astype(int)), T["size"].astype(float))); d = []
for e in ev:
    if e["kind"] == "rung_fill": last = {**globals().get("last", {}), (e["symbol"], round(e["weight"], 10)): e}
    elif e["kind"] in ("rung_tp", "rung_sl", "rung_timeout"):
        f = last.get((e["symbol"], round(e["weight"], 10)))
        if f is None: continue
        r = {3.0: 0, 4.0: 1}.get(f.get("rung")); t = pd.Timestamp(f["t"]).floor("4h"); ks = hist.M3_R2_RUNG
        d.append((yr(f["t"]), L.get((t, f["symbol"], ks.get(r, -1)), np.nan), 100 * float(e["ret"])))
d = pd.DataFrame(d, columns=["y", "a", "ret"]); print("dip trades", len(d), "with an agent size", int(d.a.notna().sum())); table(d[d.y < 4], "a", [.5, 1.0, 1.5]); print("  incl. last year"); table(d, "a", [.5, 1.0, 1.5])
