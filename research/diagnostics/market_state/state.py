"""PLAN.md: builds the table of states (hourly, as known then) and answers questions A and B on the selection years."""
import gc, sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
R = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parent; S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); Z = np.load(R / "artifacts/kaggle_trader2/data/bars.npz"); names = [str(x) for x in Z["names"]]; A = Z["anchors"]
g0 = pd.Timestamp("2020-09-01", tz="UTC"); LAST = sys.argv[1:] == ["last"]; G = pd.date_range(g0, pd.Timestamp("2026-09-24" if LAST else "2025-09-24", tz="UTC"), freq="1h", inclusive="left"); h0 = int(g0.timestamp()) // 3600; M = pd.DataFrame(index=G); utc = lambda x: pd.to_datetime(x, utc=True).astype("datetime64[ns, UTC]")
def asof(t, v, delay="0min", limit="12h"):  # value known at each hour of G
    d = pd.DataFrame({"t": pd.Series(pd.DatetimeIndex(utc(pd.Series(t))) + pd.Timedelta(delay)), "v": np.asarray(v, float)}).dropna().sort_values("t"); return pd.merge_asof(pd.DataFrame({"t": G}), d, on="t", tolerance=pd.Timedelta(limit)).v.to_numpy()
D_ = lambda x, k: x - pd.Series(x).shift(k).to_numpy(); mean = lambda x, k: pd.Series(x).rolling(k, min_periods=k // 2).mean().to_numpy(); sd = lambda x, k: pd.Series(x).rolling(k, min_periods=k // 2).std().to_numpy()
# hourly closes of all coins known at the hour (close of the hour before), from the 4 h opens of the trader data for alts, 1 h candles for BTC
px = {}
for si, s in enumerate(names):
    j = np.flatnonzero((Z["coin"] == si) & (Z["clock"] == Z["clock"][Z["coin"] == si].min())); r = np.log1p(np.nan_to_num(Z["ret"][j])); lp = np.r_[0., np.cumsum(r)[:-1]]; px[s] = asof(pd.to_datetime(Z["T"][j] * 60, unit="s", utc=True), np.where(np.isfinite(Z["sig"][j]), lp, np.nan), limit="8h")
PX = np.stack([px[s] for s in names], 1); b = px["BTCUSDT"]; bv = sd(D_(b, 1), 24 * 60) * 24 ** .5
for k in (1, 7, 28, 90): M[f"btc{k}"] = D_(b, 24 * k) / bv / k ** .5
M["btc200"] = (b - mean(b, 4800)) / bv / 14; M["btcvol"] = np.log(sd(D_(b, 1), 168) / sd(D_(b, 1), 24 * 90))
for k in (1, 7, 28):
    x = PX - pd.DataFrame(PX).shift(24 * k).to_numpy(); M[f"up{k}"] = np.where(np.isfinite(x).sum(1) > 20, np.nanmean(np.where(np.isfinite(x), x > 0, np.nan), 1), np.nan) - .5
    if k == 7: M["disp"] = np.log(np.nanstd(x, 1) + 1e-4)
x = pd.DataFrame(PX).diff(4); M["common"] = (x.mean(axis=1).rolling(168, min_periods=80).var() / x.rolling(168, min_periods=80).var().mean(axis=1)).to_numpy(); del x
d = pd.read_parquet(R / "data/raw/dvol_20260924/dvol_hourly.parquet"); v = np.log(asof(d.avail_utc, d.dvol_close)); M["dvol"], M["dvol1"], M["dvol7"], M["dvolrv"] = v, D_(v, 24), D_(v, 168), v - np.log(sd(D_(b, 1), 168) * 8760 ** .5 * 100)
F, FC = {}, {}
for s in names:
    p = R / f"data/raw/binance_premium_20260928/{s}_funding.parquet" if s in S else R / f"data/raw/xs_universe_20260924/{s}_funding.parquet"
    if not p.exists(): continue
    d = pd.read_parquet(p); f = asof(d["calc_time" if s in S else "fundingTime"], d["last_funding_rate" if s in S else "fundingRate"]) * 1e4; F[s] = f; FC[s] = np.stack([np.clip(f, -30, 30), np.clip(mean(f, 168), -30, 30)], 1)
f = np.nanmean([F[s] for s in S], 0); M["fund"], M["fund7"], M["fundbtc7"] = np.clip(f, -30, 30), mean(f, 168), mean(F["BTCUSDT"], 168); a_ = np.stack(list(F.values()), 1); M["fundneg"] = np.nanmean(np.where(np.isfinite(a_), a_ < 0, np.nan), 1); print("funding for", len(F), "coins", flush=True)
q = {k: [] for k in ("oi", "top", "ret", "tak", "pre")}
for s in S:
    d = pd.read_parquet(R / f"data/raw/um_metrics_20260926/{s}_metrics.parquet")
    for k, c in (("oi", "sum_open_interest"), ("top", "sum_toptrader_long_short_ratio"), ("ret", "count_long_short_ratio"), ("tak", "sum_taker_long_short_vol_ratio")): w = d[c].to_numpy(float); q[k].append(asof(d.create_time, np.log(np.where(w > 0, w, np.nan)), "10min", "6h"))
    d = pd.read_parquet(R / f"data/raw/binance_premium_20260928/{s}_premium_1m.parquet", columns=["open_time", "close"]); d = d.set_index(utc(d.open_time)).close.resample("1h").mean(); q["pre"].append(asof(d.index + pd.Timedelta("1h"), d.to_numpy() * 1e4)); del d; gc.collect()
nm = lambda k: np.nanmean(q[k], 0); oi = q["oi"]; M["oib1"], M["oib7"] = D_(oi[1], 24), D_(oi[1], 168); M["oi1"], M["oi7"] = np.nanmean([D_(x, 24) for x in oi], 0), np.nanmean([D_(x, 168) for x in oi], 0)
for k in ("top", "ret"): M[k] = np.nanmean([x - mean(x, 720) for x in q[k]], 0)
M["tak"] = mean(nm("tak"), 24); M["pre4"], M["pre24"] = mean(nm("pre"), 4), mean(nm("pre"), 24)
d = pd.read_parquet(R / "data/raw/coinbase_20260925/BTC-USD_1h.parquet"); k = pd.read_parquet(R / "data/raw/ma_ribbon_20260924/klines_1h.parquet", columns=["open_time", "close"]); c = pd.Series(d.close.to_numpy(float), utc(d.open_time)); k = pd.Series(k.close.to_numpy(float), utc(k.open_time)); w = np.log(c[~c.index.duplicated()] / k[~k.index.duplicated()]).dropna() * 1e4; w = asof(w.index + pd.Timedelta("1h"), w.to_numpy()); M["cb"] = w - mean(w, 168); M["cb7"] = mean(w, 168) - mean(w, 720)
d = pd.read_parquet(R / "data/raw/bitfinex_20261004/bitfinex_margin_1h.parquet"); w = np.log(asof(d.index, d.BTC_long, "2h", "12h")); M["bfx7"] = D_(w, 168); M = M.replace([np.inf, -np.inf], np.nan); mc = list(M.columns); MV = M.to_numpy("float32"); print("market inputs", len(mc), "missing share by input after 2021-09", {c: round(float(M[c][M.index >= "2021-09-24"].isna().mean()), 2) for c in mc if M[c][M.index >= "2021-09-24"].isna().mean() > .02}, flush=True)
DIRL = [mc.index(c) for c in mc if c not in ("btcvol", "disp", "common", "dvol", "dvol1", "dvol7", "dvolrv")]
def state(T, coin, own, side):
    i = T // 60 - h0; ok = (i >= 0) & (i < len(MV)); x = np.full((len(T), len(mc)), np.nan, "float32"); x[ok] = MV[i[ok]]; fc = np.full((len(T), 2), np.nan, "float32")
    for si, s in enumerate(names):
        if s in FC: j = np.flatnonzero((coin == si) & ok); fc[j] = FC[s][i[j]]
    d = np.c_[x[:, DIRL], fc, own[:, :6]]; h = (T // 60 % 24) / 24 * 2 * np.pi; return np.c_[x, fc, own, np.sin(h), np.cos(h), d * side[:, None], side].astype("float32")
def fit(kind, X, y, w, Xt):
    if kind[:2] == "GB": m = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=300, min_samples_leaf=1000, l2_regularization=5., random_state=1 if kind == "GB2" else 0).fit(X, y, w); return m.predict(Xt), m.predict(X)
    srt = [np.sort(c[np.isfinite(c)][::max(1, len(X) // 5000)]) for c in X.T]; f = lambda Q: np.nan_to_num(np.stack([np.where(np.isfinite(c), np.searchsorted(s, np.nan_to_num(c)) / max(len(s), 1) - .5, 0.) for c, s in zip(Q.T, srt)], 1)); m = Ridge(alpha=len(X) * .02).fit(f(X), y, w); return m.predict(f(Xt)), m.predict(f(X))
def judge(tag, p, y, T, yr):
    rk = lambda v: pd.Series(v).groupby(yr).rank(pct=True).to_numpy() - .5; u, w = rk(p), rk(y); pr = u * w; e = pd.Series(pr).groupby(T // 1440).sum(); t = e.sum() / np.sqrt((e ** 2).sum()); ic = [round(float(np.corrcoef(u[yr == a], w[yr == a])[0, 1]), 3) for a in range(4)]; e2 = float(np.corrcoef(u[yr < 2], w[yr < 2])[0, 1]); th = [[round(float(y[(yr == a) & (u > lo) & (u <= hi)].mean()), 3) for lo, hi in ((-.51, -.167), (-.167, .167), (.167, .51))] for a in range(4)]
    print(f"{tag} rank correlation by year {ic} 2021-22 {e2:+.3f} t {t:+.1f} | mean outcome by third of the forecast {th}", "PASS" if sum(x > 0 for x in ic) >= 3 and e2 > 0 and t >= 2.5 else "fail", flush=True)
# A
coin, clock, T, sig, te, rl, hv = (Z[k] for k in ("coin", "clock", "T", "sig", "teach", "real", "have")); r = np.nan_to_num(Z["ret"]); c = np.r_[0., np.cumsum(r)]; key = coin * 10 + clock; n = len(T); e = np.minimum(np.arange(n) + 6, n); same = np.r_[key, [-1] * 6][np.arange(n) + 5] == key; y = np.where(same & np.isfinite(sig) & (sig > 0), np.clip((c[e] - c[:-1]) / sig / 6 ** .5, -5, 5), np.nan); own = np.c_[Z["dir"][:, 16:22], Z["neu"][:, 16:17]].astype("float32"); mj = coin < 5
a1 = np.flatnonzero(np.isfinite(te) & (te != 0) & np.isfinite(y) & (T < A[4]) & (mj | (np.arange(n) % 3 == 0))); a2 = np.flatnonzero(hv & (rl != 0) & np.isfinite(y) & (LAST | (T < A[4]))); sA = np.concatenate([np.sign(te[a1]), np.sign(rl[a2])]); ix = np.concatenate([a1, a2]); real = np.r_[np.zeros(len(a1), bool), np.ones(len(a2), bool)]; XA = state(T[ix], coin[ix], own[ix], sA); yA = sA * y[ix]; TA = T[ix]; yrA = np.searchsorted(A, TA, side="right") - 1; print("A rows", len(ix), "of them real", int(real.sum()), XA.shape, flush=True); out = {}
for kind in ("GB", "GB2") if LAST else ("GB", "GB2", "RR"):
    p, z = np.full(len(ix), np.nan), np.full(len(ix), np.nan)
    for a in ((4,) if LAST else range(4)): tr = TA + 1440 < A[a] - 10080; q_ = real & (yrA == a); f, g = fit(kind, XA[tr], yA[tr], np.where(real[tr], 4., 1.), XA[q_]); p[q_] = f; z[q_] = (f - g.mean()) / max(g.std(), 1e-6)
    k = np.isfinite(p); LAST or judge(f"A {kind}", p[k], yA[k], TA[k], yrA[k]); out[kind] = z[k]
pd.DataFrame({"T": TA[k], "coin": coin[ix][k], "clock": clock[ix][k], **out}).to_parquet(H / ("trend_last.parquet" if LAST else "trend.parquet")); del XA; gc.collect(); LAST and sys.exit(0)
# B
C = {k: v for k, v in np.load(R / "artifacts/kaggle_crash/data/crash.npz").items() if k != "q"}; assert [str(x) for x in C["names"]] == names; t = C["T"]; k = t < A[4]; oc = pd.DataFrame({"coin": coin, "clock": clock, "T": T, "i": np.arange(n)}); X0 = pd.DataFrame({"coin": C["coin"], "T": t, "clock": C["clock"]}).merge(oc.drop_duplicates(["coin", "T"])[["coin", "T", "i"]], on=["coin", "T"], how="left").i.to_numpy(); miss = ~np.isfinite(X0); ow = np.full((len(t), own.shape[1]), np.nan, "float32"); ow[~miss] = own[X0[~miss].astype(int)]; XB = np.c_[state(t, C["coin"], ow, np.ones(len(t))), C["tab"]]; yB = np.clip(C["y"], -6, 6); yrB = np.searchsorted(A, t, side="right") - 1; print("B rows", int(k.sum()), "without own state", round(float(miss.mean()), 2), flush=True)
sc = pd.read_parquet(R / "research/diagnostics/residual/features.parquet", columns=["T", "coin", "clock", "rung", "res"]); K_ = pd.DataFrame({"T": t, "coin": C["coin"], "clock": C["clock"], "rung": C["rung"]}).merge(sc, on=["T", "coin", "clock", "rung"], how="left").res.to_numpy(); out = {}
for kind in ("GB", "RR"):
    p = np.full(len(t), np.nan); f3 = np.full(len(t), np.nan)
    for a in range(4): tr = C["exit"] < A[a] - 10080; q_ = (C["coin"] < 5) & (yrB == a); f, g = fit(kind, XB[tr], yB[tr], np.ones(int(tr.sum())), XB[q_]); p[q_] = f; lo, hi = np.quantile(g, [1 / 3, 2 / 3]); f3[q_] = np.where(f >= hi, 1.25, np.where(f <= lo, .75, 1.))
    j = np.isfinite(p) & np.isfinite(K_); judge(f"B {kind} against the outcome ", p[j], yB[j], t[j], yrB[j]); judge(f"B {kind} against the residual", p[j], K_[j], t[j], yrB[j]); out[kind] = f3[j]
pd.DataFrame({"T": t[j], "coin": C["coin"][j], "clock": C["clock"][j], "rung": C["rung"][j], **out}).to_parquet(H / "dips.parquet")
