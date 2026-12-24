"""PLAN.md final check (4): the 75 unseen days, G2 with the frozen dip agents as deployed, and the finalist BD85. One run, frozen rules."""
import torch  # noqa: F401
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import prospective_g2 as pg  # noqa: E402  (importable module: worker processes need it)
H4 = pg.H4; sp = importlib.util.spec_from_file_location("g2conf_run_u", Path(__file__).parent / "run.py"); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)


def tilted_book(live):
    """|w|^1.5 x 0.85 at the trailing 90-day gross of the untilted book: research book (bear rule applied) up to the live rows, then the live rows."""
    fw = pg._load("fw_u", "scripts/forward_v205.py"); eu = pg._load("eu_u", "research/parallel/rounds/parallel-20260906-r2/v221/v221_grid_hysteresis.py").eu; b, o = eu.er.v154_books(); w = fw.research_books_d2(eu).reindex(b.index).fillna(0.0)[list(live.columns)]
    x = o["BTCUSDT"].reindex(b.index); bear = (x < x.rolling(1200, min_periods=600).mean()).to_numpy(); w.loc[bear] = w.loc[bear].where(w.loc[bear] <= 0, w.loc[bear] * .5)
    a = pd.concat([w[w.index < live.index.min()], live]).sort_index(); return .85 * R.slope_book(a, "p15").loc[live.index]


if __name__ == "__main__":
    start, end = pd.Timestamp("2026-10-09", tz="UTC"), pd.Timestamp("2026-12-23", tz="UTC"); sc = pg.harness(); so = sc.scorer(start); w, _ = pg.books(end, start); f = pg.c2_feed(start, end, so.SYMS)
    t = pd.read_parquet(R.TABLES / "r2_table_s0.parquet"); t = t[t["T"] > t["T"].max() - pd.Timedelta(days=90)]; sq = float(t["size"].mean() / (t["size"] ** 2).mean()); tb = tilted_book(w); print("square constant", round(sq, 3), "mean gross", round(w.abs().sum(axis=1).mean(), 3), "tilted", round(tb.abs().sum(axis=1).mean(), 3))
    A = {"agents": True}; rows = {"G2_noagent": {}, "G2": A, "C2": {**A, "feed": "c2"}, "DIP": {**A, "book": 0.0}, "BOOK": {"dip": 0.0}, "REF85": {**A, "book": .85}, "BD85": {**A, "books": tb, "square": sq}}
    ph = dict(pg._phase((k, start, end, w, {"c2": f}, rows)) for k in range(4)); out = {}
    for n in rows:
        e, mn = so.hourly_mix({str(s): ph[s][n] for s in range(4)}, start + H4, end + pd.Timedelta(hours=3)); pk = np.maximum.accumulate(np.concatenate([[1.0], e.to_numpy()]))[1:]; r = [x[-1] for s in ph.values() for x in s[n]["rungs"]]
        out[n] = dict(total=round(100 * float(e.iloc[-1] - 1), 2), dd=round(100 * float(np.max(1 - np.minimum(e, mn) / pk)), 2), dips=len(r), by_clock=[round(100 * (ph[s][n]["eq"][-1] - 1), 1) for s in range(4)]); print(n, out[n], flush=True)
    (Path(__file__).parent / "unseen.json").write_text(json.dumps(out, indent=1))
