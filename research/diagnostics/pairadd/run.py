"""PLAN.md. run.py dev | clean"""
import importlib.util, itertools, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[2]; S = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]; U = lambda t: pd.Timestamp(t, tz="UTC"); W = .25; s = importlib.util.spec_from_file_location("rm", R / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm)
def hourly(sym, end):
    d = [pd.read_parquet(p, columns=["open_time", "open", "close"]) for p in (R / f"data/raw/bybit_linear_1m_20261004/{sym}_1m.parquet", R / f"data/raw/bybit_1m_oos_20261224/{sym}_1m.parquet")]; d = pd.concat(d).drop_duplicates("open_time"); d.index = pd.to_datetime(d.open_time, unit="ms", utc=True); d = d.sort_index(); d = d[d.index < end]; b = pd.DataFrame({"open": d.open.resample("1h").first(), "close": d.close.resample("1h").last()})
    f = R / ("data/raw/ma_ribbon_20260924/klines_1h.parquet" if sym == "BTCUSDT" else f"data/raw/majors_intraday_20260924/{sym}_1h.parquet"); a = pd.read_parquet(f, columns=["open_time", "open", "close"]); a.index = pd.to_datetime(a.open_time, utc=True); a = a[(a.index < b.index[0]) & (a.index >= U("2021-06-01"))][["open", "close"]].astype(float); return pd.concat([a, b])
def b1(start, end):
    X = {k: hourly(k, end) for k in S}; g = pd.date_range(U("2021-06-01"), end, freq="1h", inclusive="left"); C, O = (np.log(pd.DataFrame({k: v[c] for k, v in X.items()}).reindex(g).ffill()) for c in ("close", "open")); out, n = [], 0
    for x, y in itertools.combinations(S, 2):
        q = C[x] - C[y]; z = ((q - q.rolling(720, min_periods=600).mean()) / q.rolling(720, min_periods=600).std()).to_numpy(); so = (O[x] - O[y]).to_numpy(); r = np.zeros(len(g)); pos = t0 = 0
        for i in range(1, len(g) - 1):
            if pos: r[i] += pos * (so[i + 1] - so[i]) - .0003 / 24
            if g[i] < start or not np.isfinite(z[i]): continue
            if pos and (z[i] * pos <= .5 or i - t0 >= 336): r[i + 1] -= 2 * .00075; pos = 0
            elif not pos and abs(z[i]) >= 2.5: pos = int(np.sign(z[i])); t0 = i; r[i + 1] -= 2 * .00075; n += 1
        out.append(pd.Series(r, g))
    return (sum(out) * .1)[start:], n   # r at hour t = earned over [open t, open t + 1h)
def alone(r, a, b): d = r[(r.index >= a) & (r.index < b)]; e = (1 + d).cumprod(); D = d.resample("1D").sum(); k = (b - a).days; return dict(total=round(100 * float(e.iloc[-1] - 1), 2), monthly=round(100 * float(e.iloc[-1] ** (365 / 12 / k) - 1), 2), sharpe=round(float(D.mean() / D.std() * 365 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1))
def years(e, m, ys):
    o = []
    for y in ys:
        a = U(f"{2021 + y}-09-24"); b = a + pd.Timedelta(days=365); q = e[(e.index > a) & (e.index <= b)]; l = m.reindex(q.index); e0 = float(e[e.index <= a].iloc[-1]) if (e.index <= a).any() else 1.; pk = np.maximum.accumulate(np.r_[e0, q.to_numpy()])[1:]; o.append((100 * (float(q.iloc[-1] / e0) ** (1 / 12) - 1), 100 * float((1 - l.to_numpy() / pk).max())))
    return np.array(o)
def combine(runs, k, r):
    z = [rm.v388.hourly(runs[q][k], U("2021-09-24 04:00"), END) for q in range(4)]; e, m = sum(x[0] for x in z) / 4, sum(x[1] for x in z) / 4; p = e.shift(1).fillna(1.); add = W * r.shift(1).reindex(e.index).fillna(0.); g = (e / p + add).to_numpy(); E = np.cumprod(g); L = np.r_[1., E[:-1]] * (m / p + add.clip(upper=0)).to_numpy(); return e, m, pd.Series(E, e.index), pd.Series(L, e.index)
stage = sys.argv[1]; END = U("2025-09-24") if stage == "dev" else rm.v388.Y1; r, n = b1(U("2021-09-24"), U("2025-09-24") if stage == "dev" else U("2026-12-23")); print("B1 alone at full size on Bybit, trades", n)
if stage == "dev": print({2021 + y: alone(r, U(f"{2021 + y}-09-24"), U(f"{2022 + y}-09-24")) for y in range(4)}, "all", alone(r, U("2021-09-24"), U("2025-09-24")))
else: print("most recent year", alone(r, U("2025-09-24"), U("2026-09-24")), "| 75 unseen days", alone(r, U("2026-10-09"), U("2026-12-23")))
runs = {k: {q: v["run"] for q, v in x.items()} for k, x in pickle.loads((R / f"research/diagnostics/rawnets/{'runs' if stage == 'dev' else 'runs_last'}.pkl").read_bytes()).items()}; ys = range(4) if stage == "dev" else [4]
for name in ("SEQ", "SEQ2"):
    A, B = [], []
    for d in range(5): e, m, E, L = combine(runs, f"{name}#{d}", r); A.append(years(e, m, ys)); B.append(years(E, L, ys))
    A, B = np.array(A), np.array(B); g = lambda z: 100 * (np.prod(1 + z[..., 0] / 100, 1) ** (1 / len(ys)) - 1); print(name, f"%/month {g(A).mean():.3f} -> {g(B).mean():.3f}", "years", A[..., 0].mean(0).round(2).tolist(), "->", B[..., 0].mean(0).round(2).tolist(), "| yearly max DD", round(float(A[..., 1].max(1).mean()), 1), "->", round(float(B[..., 1].max(1).mean()), 1))
D = r.resample("1D").sum(); k = combine(runs, "SEQ#0", r)[0].resample("1D").last().pct_change(); j = pd.concat([D, k], axis=1).dropna(); j = j[j.index >= U(f"{2021 + ys[0]}-09-24")]; print("daily correlation with K12S", round(float(j.corr().iloc[0, 1]), 2))
