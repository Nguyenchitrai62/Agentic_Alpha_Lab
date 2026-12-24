"""PLAN.md: inputs of every fit of the six members (from phase_books' audited builders and cached fits) -> artifacts/kaggle_bag/data/<member>_<kind>.npz"""
import importlib.util
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; O = ROOT / "artifacts/kaggle_bag/data"; O.mkdir(parents=True, exist_ok=True)
s = importlib.util.spec_from_file_location("pb", ROOT / "research/diagnostics/phase_books/phase_books.py"); pb = importlib.util.module_from_spec(s); s.loader.exec_module(pb); src = pb.Sources(0, native=True); new = []
def log(m):
    if "fit " in m or "mismatch" in m: new.append(m)
S5 = ["BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
def dump(member, kind, panel, feats, ys, gap, emb):
    f = O / f"{member}_{kind}.npz"
    if f.exists(): return
    t = pd.DatetimeIndex(panel["t"]).as_unit("s").asi8 // 14400; np.savez_compressed(f, x=panel[list(feats)].to_numpy("float64"), y=panel[ys].to_numpy("float64"), t=t, sym=np.array([S5.index(q) for q in panel["sym"]], "int8"), gap=np.array(gap), emb=emb); print(f.name, len(panel), "rows", len(feats), "inputs", ys, "gap", gap, "embargo", emb, f.stat().st_size // 10 ** 6, "MB", flush=True)
class Dump(pb.Checkpointer):
    def wrap_tp(self, kind, fn, emb, feats_of):
        w = super().wrap_tp(kind, fn, emb, feats_of); m = self.dir.name
        def g(panel, a, *args):
            ys = ["y"] if kind == "v92" else [f"y{h}" for h in HS[kind]]; dump(m, kind, panel, feats_of(args), ys, [43] if kind == "v92" else [h + 1 for h in HS[kind]], emb); return w(panel, a, *args)
        return g
    def wrap_vp(self, fn, v129, emb):
        add = v129.add_fv; w = super().wrap_vp(fn, v129, emb); m = self.dir.name
        def g(panel, feats, anchors, e): dump(m, "vol103" if "tbr_1" in feats else "vol92", add(panel), feats, ["fv"], [44], e); return w(panel, feats, anchors, e)
        return g
HS = {}; pb.Checkpointer = Dump; fits0 = pb._patch_fits
def patch(v144, ck): HS["v94"], HS["v103"] = v144.v115.v114.v113.v94.HORIZONS, v144.v103.HS; assert v144.v115.v114.v113.v92.H == 42; return fits0(v144, ck)
pb._patch_fits = patch
for m in ("A", "B", "D"):
    b, _ = pb.build_member(m, "quarterly", src, log); o = pd.read_parquet(pb.OUT / f"member_{m}q_s0_native.parquet"); print(m, "book from the cached fits equals the stored one:", bool(np.allclose(b.reindex(o.index)[o.columns], o, atol=1e-12)), "| new fits", len(new), flush=True); assert not new, new[:2]
