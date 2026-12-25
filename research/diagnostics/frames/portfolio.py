"""PLAN.md, portfolio test: an extra dip sleeve (bars of B minutes, chosen by its network) next to K12S, Bybit candles. portfolio.py dev | clean"""
import importlib.util, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; U = lambda t: pd.Timestamp(t, tz="UTC"); s = importlib.util.spec_from_file_location("rm", R / "research/diagnostics/r2_decompose5/reset_metric.py"); rm = importlib.util.module_from_spec(s); s.loader.exec_module(rm)
S = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"); K = (2.5, 3., 3.5, 4., 5.); stage = sys.argv[1]; END = U("2025-09-24") if stage == "dev" else rm.v388.Y1; A0 = U("2021-09-24"); G = pd.date_range(U("2021-06-01"), END, freq="1min", inclusive="left"); b0 = int(G[0].timestamp()) // 60; m0 = int(A0.timestamp()) // 60; ys = range(4) if stage == "dev" else [4]
M = {}
for s_ in S:
    d = pd.read_parquet(R / f"data/raw/bybit_linear_1m_20261004/{s_}_1m.parquet", columns=["open_time", "open", "high", "low", "close"]); d.index = pd.to_datetime(d.open_time, unit="ms", utc=True); d = d[~d.index.duplicated()].reindex(G); M[s_] = [d[c].to_numpy("float64") for c in ("open", "high", "low", "close")]
# mean risk (weight x sigma) per dip fill of K12C on its clocks, selection years; weights only
q = []
for k in range(4):
    z = pickle.load(open(R / f"artifacts/exits_{k}.pkl", "rb")); at = pd.DatetimeIndex(z["idx"]); O = z["O"]
    for e in z["ev"]:
        if e["kind"] == "rung_fill": i = int(at.searchsorted(e["t"], side="right")) - 1; o = float(O[i, z["cols"].index(e["symbol"])]); q.append(e["weight"] * (1 - e["price"] / o) / e["rung"])
UNIT = float(np.mean(q)); print("K12C dip fills", len(q), "mean weight x sigma", round(UNIT, 6))
def forecasts(B, tr):
    f = {}
    if B == 480: D = np.load(R / "artifacts/kaggle_f480/data/fills.npz"); T, c, r = D["T"], D["coin"], D["rung"]
    for a in ys:
        if B == 480: z = np.load(R / f"artifacts/kaggle_f480/out/pred_{a}.npz"); w = z["row"]; f.update(zip(zip(T[w].tolist(), c[w].tolist(), r[w].tolist()), z[f"p{tr}"].tolist()))
        else: z = np.load(R / f"artifacts/kaggle_crash/{'seed2/' if tr else ''}out/crash_{a}.npz"); f.update(zip(zip(z["T"].tolist(), z["coin"].tolist(), z["rung"].tolist()), z["seq"].tolist()))
    return f
def fills(B):
    n, st0, H = 60 * 1440 // B, max(1, B * 16 // 240), []
    for c in range(B // 60):
        a = np.arange(c * 60, len(G) - B - 1, B); sg = {}
        for si, s_ in enumerate(S): sg[si] = pd.Series(M[s_][0][a]).pct_change(fill_method=None).rolling(n, min_periods=int(n * .8)).std().to_numpy()
        for j, i in enumerate(a):
            if i + b0 < m0: continue
            for si, s_ in enumerate(S):
                o, h, l, cl = M[s_]; g = sg[si][j]; o0 = o[i]
                if not np.isfinite(g) or g <= 0 or not np.isfinite(o[i + B]): continue
                L = l[i:i + B]
                if not L[st0:B - 1].min() < o0 * (1 - K[0] * g) * (1 - 2e-4): continue
                X, C5, mk = h[i:i + B], cl[i:i + B], np.arange(B)
                for r, k in enumerate(K):
                    e = o0 * (1 - k * g); w = np.flatnonzero(L[st0:B - 1] < e * (1 - 2e-4))
                    if not len(w): break
                    f = st0 + int(w[0]); t = np.flatnonzero(X[f + 1:] > e * (1 + g) * (1 + 2e-4)); t = f + 1 + t[0] if len(t) else 10 ** 6; q = np.flatnonzero((mk > f) & (mk % 5 == 4) & (C5 < e * (1 - 4 * g))); q = q[0] if len(q) else 10 ** 6; bk = np.flatnonzero(L[f:] < e * (1 - 8 * g)); bk = f + bk[0] if len(bk) else 10 ** 6; x = min(t, q, bk)
                    if x == 10 ** 6: px, fee, u = o[i + B], .00095, B - 1
                    elif bk <= min(t, q): px, fee, u = (e * (1 - 8 * g) + L[bk]) / 2, .00075, bk
                    elif q < t: px, fee, u = (o[i + q + 1] + l[i + q + 1]) / 2, .00075, min(q + 1, B - 1)
                    else: px, fee, u = e * (1 + g), .0004, t
                    y = px / e - 1 - fee - 1e-4 * ((i + b0 + u + 1) // 480 - (i + b0 + f) // 480)
                    nb = sum(1 for sj in range(5) if sj != si and np.isfinite(sg[sj][j]) and M[S[sj]][3][i + f - 1] <= M[S[sj]][0][i] * (1 - 2.5 * sg[sj][j])); H.append((c, i + f, i + u, si, r, e, g, y, 1 / (1 + nb), i + b0))
    return H
def sleeve(H, F, B, thr=.10):
    """-> per hour: change of the marked result, and its low point against the hour's start (fractions of the whole account, full unit)"""
    N = len(G); real, mark, low = np.zeros(N), np.zeros(N), np.zeros(N); nc = B // 60; opened = {c: [] for c in range(nc)}; pick = [x for x in H if F.get((x[9], x[3], x[4]), -9) > thr]; m = np.mean([x[8] for x in pick]); tot = []; miss = sum((x[9], x[3], x[4]) not in F for x in H)
    for c, f, u, si, r, e, g, y, cor, T in sorted(pick, key=lambda x: x[1]):
        q = [z for z in opened[c] if z[0] >= f]; w = UNIT / g * cor / m
        if sum(z[1] for z in q) + w * (4 * g + .02) > .312 or sum(z[2] for z in q) + w > 2.: opened[c] = q; continue
        q.append((u, w * (4 * g + .02), w)); opened[c] = q; v = w / nc; cl, l = M[S[si]][3], M[S[si]][2]; real[u] += v * y; low[f:u + 1] += v * np.minimum(l[f:u + 1] / e - 1, 0 if f == u else 9); mark[f:u] += v * (cl[f:u] / e - 1); tot.append((f, v * y))
    cum = np.cumsum(real); end = cum + mark; lo = np.r_[0., cum[:-1]] + np.minimum(low, mark); lo = np.minimum(lo, end); h = np.arange(0, N, 60); e = end[h + 59]; p = np.r_[0., e[:-1]]; lw = np.minimum.reduceat(lo, h) - p; ix = G[h] + pd.Timedelta(hours=1)
    return pd.Series(e - p, ix), pd.Series(np.minimum(lw, 0), ix), tot, miss / len(H)
def years(e, m):
    o = []
    for y in ys:
        a = U(f"{2021 + y}-09-24"); b = a + pd.Timedelta(days=365); q = e[(e.index > a) & (e.index <= b)]; l = m.reindex(q.index); z = e[e.index <= a]; e0 = float(z.iloc[-1]) if len(z) else 1.; pk = np.maximum.accumulate(np.r_[e0, q.to_numpy()])[1:]; o.append((100 * (float(q.iloc[-1] / e0) ** (1 / 12) - 1), 100 * float((1 - l.to_numpy() / pk).max())))
    return np.array(o)
runs = {k: {n: v["run"] for n, v in x.items()} for k, x in pickle.loads((R / f"research/diagnostics/rawnets/{'runs' if stage == 'dev' else 'runs_last'}.pkl").read_bytes()).items()}
def base(k): z = [rm.v388.hourly(runs[q][k], U("2021-09-24 04:00"), END) for q in range(4)]; return sum(x[0] for x in z) / 4, sum(x[1] for x in z) / 4
def add(e, m, d, l, W): p = e.shift(1).fillna(1.); d, l = (W * x.reindex(e.index).fillna(0.) for x in (d, l)); g = (e / p + d).to_numpy(); E = np.cumprod(g); return pd.Series(E, e.index), pd.Series(np.r_[1., E[:-1]] * (np.minimum(m / p, e / p) + l).to_numpy(), e.index)
def full(e, m): return 100 * float((1 - m / e.cummax()).max())
HF = {B: fills(B) for B in ((480, 240) if stage == "dev" else (480,))}
for tr, name in enumerate(("SEQ", "SEQ2")):
    E0 = [base(f"{name}#{d}") for d in range(5)]; Y0 = np.array([years(*x) for x in E0]); gm = lambda z: 100 * (np.prod(1 + z[..., 0] / 100, 1) ** (1 / len(ys)) - 1); print(f"training {tr + 1} K12S          {gm(Y0).mean():.2f} years {Y0[..., 0].mean(0).round(2).tolist()} yearly DD {Y0[..., 1].max(1).mean():.1f} full {np.mean([full(*x) for x in E0]):.1f}")
    for B, H in HF.items():
        d, l, tot, miss = sleeve(H, forecasts(B, tr), B); c = (1 + d[d.index > A0]).cumprod(); al = [100 * (float((1 + d[(d.index > U(f"{2021 + y}-09-24")) & (d.index <= U(f"{2021 + y}-09-24") + pd.Timedelta(days=365))]).prod()) ** (1 / 12) - 1) for y in ys]; dd = d.resample("1D").sum(); cr = pd.concat([dd, E0[0][0].resample("1D").last().pct_change()], axis=1).dropna().corr().iloc[0, 1]
        print(f"   {B} min sleeve alone, full unit: %/month by year {np.round(al, 2).tolist()} fills {len(tot)}, Bybit fills without a forecast {miss:.1%}, daily correlation with K12S {cr:.2f}")
        for W in (.5, 1.): Z = [add(*x, d, l, W) for x in E0]; Y = np.array([years(*x) for x in Z]); dg = gm(Y) - gm(Y0); print(f"   {'A' if B == 480 else 'C'}{int(100 * W):<4d} {gm(Y).mean():.2f} gain {dg.mean():+.2f} years {Y[..., 0].mean(0).round(2).tolist()} yearly DD {Y[..., 1].max(1).mean():.1f} full {np.mean([full(*x) for x in Z]):.1f}")
