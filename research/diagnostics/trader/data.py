"""PLAN.md: per coin and clock the 4 h bars with their inputs -> artifacts/kaggle_trader/data/bars.npz. data.py [coins, for a check]"""
import gc, glob, importlib.util, re, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; src = (R / "research/diagnostics/rawnets/data_crash.py").read_text(encoding="utf-8"); exec(compile(src[:src.index("def steps(m)")].replace("Path(__file__).resolve().parents[3]", "R"), "loader", "exec"))
b0 = int(G[0].timestamp()) // 60; names = list(MAJ) + sorted({re.sub(r"_1m_20.*", "", Path(f).name) for d in D[2:] for f in glob.glob(str(d / "*_1m_20*.parquet"))} - set(MAJ)); names = names[:int(sys.argv[1])] if len(sys.argv) > 1 else names
def bars(m, c):
    """rows = 4 h bars; row j is known at open j (inputs from the bar before it), ret = open j -> open j + 1"""
    o, h, l, cl, q, tk = (m[k].to_numpy("float64") for k in ("open", "high", "low", "close", "q", "tk")); n = (len(o) - c * 60) // 240; s = slice(c * 60, c * 60 + n * 240); op = o[s].reshape(n, 240)[:, 0]; r = pd.Series(op).pct_change(fill_method=None); sg = r.rolling(360, min_periods=240).std().to_numpy()
    H, L, C, Q, K_ = (x[s].reshape(n, 8, 30) for x in (h, l, cl, q, tk)); O8 = o[s].reshape(n, 8, 30)[:, :, 0]; nx = np.c_[O8[:, 1:], C[:, 7, 29]]
    with np.errstate(all="ignore"):
        r8 = nx / O8 - 1; g8 = np.nanmax(H, 2) / np.nanmin(L, 2) - 1; v8 = np.nansum(Q, 2); av = pd.Series(v8.mean(1)).rolling(180, min_periods=60).mean().to_numpy(); t8 = np.nansum(K_, 2) / np.maximum(v8, 1e-9) - .5; v8 = np.log(v8 / np.maximum(av, 1e-9)[:, None] + .05)
    f = lambda x: np.vstack([np.full((1, x.shape[1]), np.nan), x[:-1]]); g = sg[:, None]; P = lambda k: pd.Series(op).pct_change(k, fill_method=None).to_numpy(); sq = lambda k: P(k) / sg / k ** .5
    z = sg / pd.Series(sg).rolling(1080, min_periods=360).median().to_numpy(); tr = np.nanmean([np.where(np.isfinite(P(k)), np.sign(P(k)), np.nan) for k in (18, 42, 84, 168)], 0); ret = np.r_[op[1:] / op[:-1] - 1, np.nan]
    D_ = np.c_[f(r8) / g * 8 ** .5, f(t8) * 4, sq(6), sq(18), sq(42), sq(168)]; N = np.c_[f(g8) / g * 2, f(v8), np.log(np.maximum(z, 1e-3))]; T = b0 + c * 60 + 240 * np.arange(n); return T, op, sg, D_, N, tr, ret, r.to_numpy()
FT, MK = [], {}
for s in names[:5]:
    m = load(s)
    for c in range(4): T, op, sg, *_, r = bars(m, c); MK.setdefault(c, []).append(np.c_[r / sg, pd.Series(op).pct_change(6, fill_method=None).to_numpy() / sg / 6 ** .5])
    del m; gc.collect()
MK = {c: np.nanmean(v, 0) for c, v in MK.items()}; out = {k: [] for k in ("dir", "neu", "trend", "ret", "sig", "T", "coin", "clock")}
for si, s in enumerate(names):
    try: m = load(s)
    except Exception as e: print("skip", s, e); continue
    for c in range(4) if si < 5 else (si % 4,):
        T, op, sg, d, n, tr, ret, _ = bars(m, c); ok = np.isfinite(d).all(1) & np.isfinite(n).all(1) & np.isfinite(tr) & np.isfinite(sg) & (sg > 0); i = np.flatnonzero(ok)
        if len(i) < 1500: continue
        i = np.arange(i[0], i[-1] + 1); d = np.c_[d, MK[c]]; hr = ((T // 60) % 24) / 24 * 2 * np.pi; n = np.c_[n, np.sin(hr), np.cos(hr)]
        for k, v in (("dir", np.clip(np.nan_to_num(d[i]), -6, 6).astype("float16")), ("neu", np.clip(np.nan_to_num(n[i]), -6, 6).astype("float16")), ("trend", np.nan_to_num(np.where(ok, tr, 0))[i].astype("float32")), ("ret", np.nan_to_num(ret[i]).astype("float32")), ("sig", np.where(ok, sg, np.nan)[i].astype("float32")), ("T", T[i]), ("coin", np.full(len(i), si)), ("clock", np.full(len(i), c))): out[k].append(v)
    del m; gc.collect()
    if si % 10 == 0: print(si, s, sum(map(len, out["T"])), flush=True)
z = {k: np.concatenate(v) for k, v in out.items()}
if len(sys.argv) < 2:
    # the real signal of the trend part on every clock: bear-adjusted books, held weight wanted at the open T
    bk = pd.read_parquet(R / "artifacts/trader_books.parquet"); real = np.zeros(len(z["T"]), "float32"); have = np.zeros(len(z["T"]), bool)
    for si, s in enumerate(names[:5]):
        for c in range(4): g = bk[bk.clock == c]; w = pd.Series(g[s].to_numpy(), g["T"].to_numpy()); j = np.flatnonzero((z["coin"] == si) & (z["clock"] == c)); v = w.reindex(z["T"][j]).to_numpy(); have[j] = np.isfinite(v); real[j] = np.nan_to_num(v)
    z["real"], z["have"] = real, have; print("bars with the real signal", int(have.sum()), "first", pd.to_datetime(int(z["T"][have].min()) * 60, unit="s"), "last", pd.to_datetime(int(z["T"][have].max()) * 60, unit="s"))
    A = np.array([int(U(f"{y}-09-24").timestamp()) // 60 for y in range(2021, 2026)]); (R / "artifacts/kaggle_trader/data").mkdir(parents=True, exist_ok=True); np.savez_compressed(R / "artifacts/kaggle_trader/data/bars.npz", names=np.array(names), anchors=A, **z)
print("bars", len(z["T"]), "coins", len(np.unique(z["coin"])), z["dir"].shape, z["neu"].shape, "| proxy signal x next return in sigma", round(float(np.nanmean(z["trend"] * z["ret"] / z["sig"])), 4))
