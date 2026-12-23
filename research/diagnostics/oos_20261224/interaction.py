"""Why G2 lost more than BOOK + DIP: per-bar scale s, governor g, dip notional and dip P&L of each run (post-hoc diagnostic)."""
try:
    import torch  # noqa
except ImportError:  # a server without torch: only the DLL load order on the research PC needs it
    pass
import sys, json, pandas as pd, numpy as np
from concurrent.futures import ProcessPoolExecutor
import score as S
A, B = pd.Timestamp("2026-10-09", tz="UTC"), pd.Timestamp("2026-12-23", tz="UTC")

def job(a):
    shift, books = a
    so = S.scorer(A); sys.path.insert(0, str(S.ROOT / "research/diagnostics/phase_offset_full"))
    import phase_offset_full as pof
    v = pof._load(f"v{shift}", pof.RD / "v221/v221_grid_hysteresis.py"); eu = v.eu; orig = eu.simulate; got = {}; cur = []
    def sim(*x, **k):
        bars, at = [], []; r = orig(*x, bars=bars, attrib=at, **k); cur.append((bars, at, k.get("events"))); return r
    real = pof._load
    def load(n, p):
        m = real(n, p)
        if hasattr(m, "eu"): eu2 = m.eu; o2 = eu2.simulate; eu2.simulate = lambda *x, **k: _wrap(o2, *x, **k)
        return m
    def _wrap(o2, *x, **k):
        bars, at = [], []; r = o2(*x, bars=bars, attrib=at, **k); cur.append((bars, at, k.get("events"))); return r
    pof._load = load
    rows = {k: S.ROWS[k] for k in ("G2", "BOOK", "DIP")}
    S.phase((shift, A, B, books, {}, rows)); out = []
    for n, (bars, at, ev) in zip(rows, cur):
        d = pd.DataFrame([(b["t"], b["scale"], b["governor"], b["equity"], sum(abs(z) for z in b["target"])) for b in bars], columns=["t", "s", "g", "eq", "gross"]).set_index("t")
        q = pd.DataFrame([(t, float(np.sum(p)), z) for t, p, z in at], columns=["t", "book_pnl", "dip_pnl"]).set_index("t"); d = d.join(q)
        e = pd.DataFrame([(pd.Timestamp(e["t"]).floor("h") - pd.Timedelta(hours=(pd.Timestamp(e["t"]).hour - shift) % 4), e["weight"]) for e in ev if e["kind"] == "rung_fill"], columns=["t", "w"])
        d["dip_notional"] = e.groupby("t").w.sum(); out.append(d.assign(run=n, shift=shift).loc[A:])
    return pd.concat(out)

if __name__ == "__main__":
    so = S.scorer(A); bk = S.replay_books(so.SYMS); b = S.bear_flags().reindex(bk.index).astype(bool).to_numpy(); bk.loc[b] = bk.loc[b].where(bk.loc[b] <= 0, bk.loc[b] * .5)
    with ProcessPoolExecutor(4) as ex: d = pd.concat(ex.map(job, [(k, bk) for k in range(4)]))
    d.to_parquet(S.HERE / "interaction.parquet")
    print(d.groupby("run")[["s", "g", "gross", "book_pnl", "dip_pnl", "dip_notional"]].agg({"s": "mean", "g": "mean", "gross": "mean", "book_pnl": "sum", "dip_pnl": "sum", "dip_notional": ["mean", "max"]}).round(4).to_string())
    x = d.reset_index().pivot_table(index=["t"], columns="run", values=["g", "s", "dip_notional", "dip_pnl", "book_pnl"], aggfunc="mean")
    w = x["dip_pnl"]["G2"].sort_values().index[:10]; print(x.loc[w].round(3).to_string())
