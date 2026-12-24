"""PLAN.md: books of U and U1 on the standard 4h grid -> U.parquet, U1.parquet (units of one member), panel.parquet."""
import importlib.util, sys, time
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
H = Path(__file__).resolve().parent; ROOT = H.parents[2]
s = importlib.util.spec_from_file_location("pb", ROOT / "research/diagnostics/phase_books/phase_books.py"); pb = importlib.util.module_from_spec(s); s.loader.exec_module(pb); T0 = time.time(); log = lambda m: print(f"{time.time() - T0:.0f}s {m}", flush=True)
pb.OUT = H; (H / "ckpt").mkdir(exist_ok=True); (H / "ckpt/std_p103_grid.pkl").write_bytes((ROOT / "research/diagnostics/phase_books/ckpt/std_p103_grid.pkl").read_bytes()); src = pb.Sources(0, native=True); RD = pb.RD


def union(schedule):
    """Builder modules whose panels carry the inputs of A, B and D together (phase_books.prepare, all merges at once)."""
    v202, tvm, v144, flo = pb._load("v202u", RD / "v202/v202_quarterly_retrain.py"), pb._load("tvu", RD / "v231/tv_indicators.py"), pb._load("v144u", RD / "v144/v144_deploy_v3.py"), pb._load("flou", RD / "v236/flow_features.py")
    ext, v103, v129 = pb._patch_data(v144, src); ck = pb.Checkpointer(0, "U", True, log); pb._patch_fits(v144, ck); pb._schedule(v144, v202, schedule); flo.D = pb.ORDERS; b92, b103, vp = ext.v92.build, v103.build, v129.vol_predict
    base = b92(); xf = pb._flow_frame(tvm, flo, ext.v92.load_asset, src); of = src.opt_frame(); cb = src.cb_frame(pb.standard_p103_grid()); drop = {c for x in (xf, of, cb) for c in x.columns if c not in ("t", "sym")}
    add = lambda p: p.merge(xf, on=["t", "sym"], how="left").merge(of, on="t", how="left").merge(cb, on="t", how="left")
    ext.v92.build = lambda: add(base); v103.build = lambda: add(b103()); v129.vol_predict = lambda p, fs, a, e: vp(p, [c for c in fs if c not in drop], a, e); return v144, ck, drop


if __name__ == "__main__":
    B = {}
    for sch in ("quarterly", "annual"):
        v144, ck, drop = union(sch); B[sch] = v144.books_v142()[1][pb.SYMS]; bad = [k for k, v in ck.leak.items() for f in v if not f["ok"]]; log(f"U {sch} {B[sch].shape} leaking fits {len(bad)} of {len(ck.leak)}; added inputs {len(drop)}"); assert not bad
    idx = B["annual"].index.union(B["quarterly"].index); f = lambda x: x.reindex(idx).fillna(0.0); (.5 * f(B["annual"]) + .5 * f(B["quarterly"])).to_parquet(H / "U.parquet")
    # U1: one forecaster on the union of both panels
    v144, ck, _ = union("annual"); ext, v103, v129, v142, v125 = v144.v115.v114.v113, v144.v103, v144.v129, v144.v142, v144.v125; v94 = ext.v94; p92 = ext.v92.build(); a = v142.add_xs(p92, v142.BASE); b = v142.add_xs(v103.build(), v142.BASE + v142.FLOWX); new = [c for c in b.columns if c not in a.columns and not c.startswith("y")]
    P = v94.add_targets(a.merge(b[["t", "sym"] + new], on=["t", "sym"], how="left")); feats = [c for c in P.columns if c not in ("y", "t", "open", "sym", "bar") and not c.startswith("y")]; P["yy"] = P[[f"y{h}" for h in v94.HORIZONS]].mean(axis=1, skipna=False); P[feats + ["t", "sym", "open", "vol42", "rib", "yy", "y18", "y42", "y84"]].loc[:, lambda x: ~x.columns.duplicated()].to_parquet(H / "panel.parquet"); log(f"U1 panel {P.shape}, inputs {len(feats)}")
    pv = v129.vol_predict(p92, [c for c in p92.columns if c not in ("y", "t", "open", "sym", "bar")], ext.v92.ANCHORS, ext.v92.EMBARGO_BARS)[0]; fits = {}; out = []
    for sch, An in (("annual", list(ext.v92.ANCHORS)), ("quarterly", pb.Q20)):
        te_all = []
        for i, an in enumerate(An):
            a0 = pd.Timestamp(an, tz="UTC"); a1 = pd.Timestamp(An[i + 1], tz="UTC") if i + 1 < len(An) else pd.Timestamp("2026-09-24", tz="UTC"); cut = a0 - pd.Timedelta(hours=4 * v94.EMBARGO_BARS); tr = P[(P.t + pd.Timedelta(hours=4 * 85) < cut) & P.yy.notna()]
            if an not in fits: fits[an] = HistGradientBoostingRegressor(max_depth=6, learning_rate=.02, max_iter=1200, min_samples_leaf=300, l2_regularization=1., early_stopping=False, random_state=0).fit(tr[feats], tr["yy"])
            te = P[(P.t >= a0) & (P.t < a1)][["t", "sym", "vol42", "rib", "y42"]].copy(); te["pred"] = fits[an].predict(P.loc[te.index, feats]); te_all.append(te); log(f"U1 {sch} {an} rows {len(tr)} IC {te[['pred', 'y42']].corr(method='spearman').iloc[0, 1]:.3f}")
        d = pd.concat(te_all, ignore_index=True); d[["t", "sym", "pred"]].to_parquet(H / f"U1_pred_{sch}.parquet"); d = d.merge(pv, on=["t", "sym"], how="left"); d["vol42"] = d["pvol"].fillna(d["vol42"]); W = v125.phased(v125.raw_ls(d), list(range(6))); out.append(W.mul(v94.vol_target_scale(p92, W), axis=0)[pb.SYMS])
    idx = out[0].index.union(out[1].index); (.5 * f(out[0]) + .5 * f(out[1])).to_parquet(H / "U1.parquet"); log("done")
