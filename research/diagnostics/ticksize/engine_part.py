"""M5 with the human schedule on the four clocks: per-bar size inputs, equity with and without dips -> bars_<clock>.pkl"""
import gc, importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[2]
s = importlib.util.spec_from_file_location("mcap", R / "research/diagnostics/oc_manualcap/oc_manualcap.py"); mc = importlib.util.module_from_spec(s); s.loader.exec_module(mc)
def phase(shift):
    sys.path.insert(0, str(R / "research/diagnostics/phase_offset_full")); import phase_offset_full as pof
    pod = pof._load("pod_ts", R / "research/diagnostics/phase_offset_dips/phase_offset_dips.py"); hist = pof._load("hist_ts", R / "backend/history_tm.py")
    v221 = pof._load("v221_ts", pof.RD / "v221/v221_grid_hysteresis.py"); fw = pof._load("fw_ts", R / "scripts/forward_v205.py"); eu, v216 = v221.eu, v221.v216; cap = {}
    eu.summarize = lambda idx, net, eq, eq_min, g, stats, eq_max=None: cap.update(idx=idx, eq=eq.copy(), eq_min=eq_min.copy()) or {}
    sh = pd.Timedelta(hours=shift); eu.v110.START, eu.v110.END = mc.DEV0 + sh, mc.Y1 + sh; b154, _ = eu.er.v154_books(); cols = list(b154.columns)
    M = pod.minutes(); opens, prep = pof.prep_idx(M, b154.index + sh, shift, cols); del M; gc.collect(); idx = prep["idx"]
    books = fw.research_books_d2(eu).reindex(b154.index).fillna(0.0)[cols].reindex(idx, method="ffill").fillna(0.0); hist.R2_TABLE = mc.TABLES / f"r2_table_s{shift}.parquet"
    hours = np.asarray((idx + pd.Timedelta(hours=4)).hour); night = (20 + shift) % 24; out = {"cols": cols}
    for name, dips in (("full", True), ("book", False)):
        kw, trade = pof.pipe_setup("v367", hist, v221, v216, idx, cols, True); pol = trade["policy"]
        trade["policy"] = lambda i, a, st, pol=pol: (("wait" if st["pos"] == 0 else "hold") if hours[i] == night else pol(i, a, st))
        kw["sleeve_start"] = 16; kw["sleeve_filter"] = lambda i, a, r: 1.0 if dips and hours[i] != night else 0.0; bars = []
        eu.simulate(books, opens, prep, trade=trade, win_start=15, events=[], bars=bars, **kw)
        out[name] = pd.DataFrame({"eq": cap["eq"], "eq_min": cap["eq_min"]}, index=cap["idx"] + pd.Timedelta(hours=8))
        if dips:
            out["bars"] = pd.DataFrame({"scale": [b["scale"] for b in bars], "gov": [b["governor"] for b in bars], **{c: [b["target"][j] for b in bars] for j, c in enumerate(cols)}}, index=pd.DatetimeIndex([b["t"] for b in bars]))
            out["const"] = float(kw["size_mult"]) * float(eu.SIZE) / 4 / float(eu.S_REF); out["align"] = kw.get("align"); out["rmap"] = dict(hist.M3_R2_RUNG); out["rungs"] = kw["rungs"]
        print(shift, name, "final equity", round(float(cap["eq"][-1]), 3), flush=True)
    (H / f"bars_{shift}.pkl").write_bytes(pickle.dumps(out))
if __name__ == "__main__":
    from multiprocessing import Pool
    for k in range(4):
        with Pool(1) as p: p.map(phase, [k])
