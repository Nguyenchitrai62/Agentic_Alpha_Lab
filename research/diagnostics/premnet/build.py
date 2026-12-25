"""PLAN.md: crash.npz + the premium channels -> artifacts/kaggle_prem/data/prem.npz. Channel values end with the minute before the fill."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; D = dict(np.load(R / "artifacts/kaggle_crash/data/crash.npz")); names, coin, E = [str(x) for x in D["names"]], D["coin"], D["fill"]; b0 = int(pd.Timestamp("2020-01-01", tz="UTC").timestamp()) // 60; N = int(E.max()) - b0 + 2
def series(s):
    f = R / f"data/raw/binance_premium_20260928/{s}_premium_1m.parquet"
    if f.exists(): d = pd.read_parquet(f, columns=["open_time", "close"]); t = pd.DatetimeIndex(d.open_time).as_unit("s").asi8 // 60; c = d.close.to_numpy("float64")
    else: d = pd.read_parquet(R / f"data/raw/premium_1m_alts_20261225/{s}.parquet"); t, c = d.t.to_numpy("int64"), d.c.to_numpy("float64")
    x = np.full(N, np.nan); m = (t >= b0) & (t < b0 + N); x[t[m] - b0] = c[m]; return x
def chan(x, e, g):  # 36 five-minute means, then 60 minutes, ending at e - 1
    w = x[e[:, None] + np.arange(-240, 0)]; five = w[:, :180].reshape(len(e), 36, 5); k = np.isfinite(five); five = np.where(k.any(2), np.nansum(five, 2) / np.maximum(k.sum(2), 1), np.nan); return np.concatenate([five, w[:, 180:]], 1) / g[:, None] * 10
X = np.zeros((len(E), 96, 2), "float32"); btc = series("BTCUSDT"); g = np.exp(D["tab"][:, 1].astype("float64")); miss = {}
for c, s in enumerate(names):
    i = np.flatnonzero(coin == c); e = E[i] - b0; v = chan(series(s), e, g[i]); miss[s] = float(np.isnan(v).mean()); X[i, :, 0] = v; X[i, :, 1] = chan(btc, e, g[i])
maj = coin < 5; print("missing share: majors", round(float(np.mean([miss[s] for s in names[:5]])), 4), "alts", round(float(np.mean([miss[s] for s in names[5:]])), 4), "worst", sorted(miss.items(), key=lambda q: -q[1])[:6], "BTC", round(float(np.isnan(X[..., 1]).mean()), 4)); X = np.clip(np.nan_to_num(X), -20, 20)
y = np.clip(D["y"], -6, 6); early = maj & (E < D["anchors"][0]); last = X[:, -1, 0]; q = np.quantile(last[early], [0, .2, .4, .6, .8, 1]); print("majors' fills before 2021-09-24 only: result by fifth of the last minute's premium (lowest first)", [round(float(y[early][(last[early] >= q[k]) & (last[early] <= q[k + 1])].mean()), 3) for k in range(5)], "sd of the channel", X.std((0, 1)).round(2))
D["q"] = np.concatenate([D["q"], X.astype("float16")], 2); O = R / "artifacts/kaggle_prem/data"; O.mkdir(parents=True, exist_ok=True); np.savez_compressed(O / "prem.npz", **D); print(D["q"].shape, (O / "prem.npz").stat().st_size // 10 ** 6, "MB")
