"""PLAN.md, checks 1 and 2 on the selection years: bar by bar result of the real signal times the share, no execution detail."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; Z = np.load(R / "artifacts/kaggle_trader2/data/bars.npz"); A = Z["anchors"]; k = (Z["coin"] < 5) & Z["have"] & (Z["T"] >= A[0]) & (Z["T"] < A[4]); D = pd.DataFrame({c: Z[c][k] for c in ("T", "coin", "clock", "real", "ret", "sig")}); D["yr"] = np.searchsorted(A, D["T"], side="right") - 1; s = pd.read_parquet(Path(__file__).parent / "trend.parquet"); D = D.merge(s, on=["T", "coin", "clock"], how="left"); D = D.sort_values(["coin", "clock", "T"]).reset_index(drop=True); rng = np.random.default_rng(0)
def pnl(sh):  # sum of weight x share x return less 4 bps per unit traded, per year, %; four clocks with a quarter each
    w = D.real * sh; w0 = w.groupby([D.coin, D.clock]).shift(1).fillna(0.); return (100 * (w * D.ret - 4e-4 * (w - w0).abs()) / 4).groupby(D.yr).sum().to_numpy()
for m in ("GB", "GB2"):
    p = np.clip(1 + .5 * D[m], 0, 1.5).where(D[m].notna(), 1.); base, own = pnl(1.), pnl(p); mean = pnl(p.groupby(D.yr).transform("mean")); print(m, "always 1", base.round(1), "model", own.round(1), "constant mean", mean.round(1), "| gain over the constant", (own - mean).round(1), "sum", round(float((own - mean).sum()), 1))
    for lag in (1, 6, 18): q = p.groupby([D.coin, D.clock]).shift(lag).fillna(1.); x = pnl(q); print(f"   {4 * lag:3d} h late: gain over the constant", (x - mean).round(1), "sum", round(float((x - mean).sum()), 1))
    # placebo: whole days (all coins and clocks together) moved inside the year
    day = (D["T"] // 1440).to_numpy(); hr = (D["T"] % 1440).to_numpy(); key = pd.MultiIndex.from_arrays([day, hr, D.coin]); V = pd.Series(p.to_numpy(), key); V = V[~V.index.duplicated()]; W = V.unstack([1, 2]).sort_index(); W = W.fillna(1.); col = W.columns.get_indexer(pd.MultiIndex.from_arrays([hr, D.coin])); di = W.index.get_indexer(day); arr = W.to_numpy(); yd = np.searchsorted(A, W.index.to_numpy() * 1440 + 1, side="right") - 1; real, ret, yr = D.real.to_numpy(), D.ret.to_numpy(), D.yr.to_numpy(); first = (D.groupby([D.coin, D.clock]).cumcount() == 0).to_numpy()
    for B in (1, 10):
        z = []
        for _ in range(2000 if B == 1 else 2000):
            to = np.arange(len(W))
            for a in range(4):
                i = np.flatnonzero(yd == a); b = [i[x:x + B] for x in range(int(rng.integers(0, B)) if B > 1 else 0, len(i), B)]; b = ([i[:len(i) - sum(map(len, b))]] if sum(map(len, b)) < len(i) else []) + b; to[i] = np.concatenate([b[x] for x in rng.permutation(len(b))])
            w = real * arr[to[di], col]; w0 = np.r_[0., w[:-1]]; w0[first] = 0.; z.append(np.bincount(yr, 100 * (w * ret - 4e-4 * np.abs(w - w0)) / 4, 4))
        z = np.array(z); t = own.sum(); print(f"   placebo, blocks of {B:2d} days: model better than {np.mean(z.sum(1) < t):.1%} in all years, by year {np.mean(z < own, 0).round(3).tolist()}; placebo sum {z.sum(1).mean():.1f} sd {z.sum(1).std():.1f}, model {t:.1f}", flush=True)
