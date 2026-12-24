"""xsml: features, walk-forward forecasts, portfolio (see PLAN.md).  model.py dev | placebo | final ROW"""
import json, pickle, sys, warnings, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingRegressor as HGB
from sklearn.linear_model import Ridge
warnings.filterwarnings("ignore")
H = Path(__file__).resolve().parent; COST, ADV = 0.00105, 0.0003; HOR = 7
Y = [pd.Timestamp(f"{y}-09-24", tz="UTC") for y in range(2021, 2027)]; END = pd.Timestamp("2026-11-23", tz="UTC")

def frames():
    p = pd.read_parquet(H / "panel.parquet"); g = pd.date_range(p.day.min(), p.day.max(), freq="D")
    return {c: p.pivot(index="day", columns="sym", values=c).reindex(g).astype(float) for c in ("high", "low", "close", "qv", "tb", "tr", "p", "f_sig", "f_hold")}

def build(F, top=60):
    """All features use days <= d-1 (shift(1) at the end); index d = decision day."""
    C = F["close"]; have = C.notna(); gap = (~have).astype(int); run = gap.rolling(6, min_periods=1).sum() >= 6            # > 5 missing days = a new listing
    age = have.astype(int).cumsum(); age = age - age.where(run).ffill().fillna(0); C0 = C.ffill(limit=5); lr = np.log(C0).diff().where(age > 1); r = lr
    need = lambda x, k: x.where(age > k)
    ret = lambda k: need(np.log(C0 / C0.shift(k)), k)
    vol30 = r.rolling(30, min_periods=25).std(); vol7 = r.rolling(7, min_periods=6).std(); qv30 = F["qv"].rolling(30, min_periods=25).median()
    U = (age >= 60) & have & F["qv"].gt(0) & vol30.gt(0) & qv30.notna(); U = U & (qv30.where(U).rank(axis=1, ascending=False) <= top)
    mk = r.where(U).mean(axis=1); vm = mk.rolling(60, min_periods=50).var()
    beta = pd.DataFrame({s: r[s].rolling(60, min_periods=50).cov(mk) for s in r}).div(vm, axis=0)
    resid = np.sqrt((r.rolling(60, min_periods=50).var() - beta ** 2 * np.asarray(vm)[:, None]).clip(lower=0))
    ts = F["tb"] / F["qv"].replace(0, np.nan); sz = F["qv"] / F["tr"].replace(0, np.nan); fs = F["f_sig"].where(have)
    X = {f"r{k}": ret(k) for k in (1, 3, 7, 14, 28, 60, 90)}
    X |= {"r28x7": ret(28) - ret(7), "r60x7": ret(60) - ret(7), "r90x7": ret(90) - ret(7), "vol7": vol7, "vol30": vol30, "volr": vol7 / vol30, "beta": beta, "resid": resid,
          "skew": r.rolling(30, min_periods=25).skew(), "max30": r.rolling(30, min_periods=25).max(), "hi90": np.log(C0 / F["high"].rolling(90, min_periods=60).max()),
          "lo90": np.log(C0 / F["low"].rolling(90, min_periods=60).min()), "qv30": np.log(qv30), "qvr": np.log(F["qv"].rolling(7, min_periods=6).median() / qv30),
          "amihud": np.log((r.abs() / F["qv"].replace(0, np.nan)).rolling(30, min_periods=25).mean()), "tk1": ts, "tk7": ts.rolling(7, min_periods=6).mean(), "tk30": ts.rolling(30, min_periods=25).mean(),
          "szr": sz.rolling(7, min_periods=6).mean() / sz.rolling(30, min_periods=25).mean(), "f1": fs, "f7": fs.rolling(7, min_periods=5).mean(), "f30": fs.rolling(30, min_periods=20).mean(), "age": age}
    X = {k: (v.where(U).rank(axis=1, pct=True) - 0.5).shift(1) for k, v in X.items()}
    return X, U.shift(1).fillna(False).astype(bool), vol30.shift(1), beta.shift(1)

def dataset(F, X, U, V):
    P = F["p"]; ok = U & P.notna(); M = P.ffill(); y = np.log(M.shift(-HOR) / P) / V
    y = (y.where(ok).rank(axis=1, pct=True) - 0.5); i, j = np.where(ok.to_numpy()); A = np.column_stack([X[k].to_numpy()[i, j] for k in X]).astype(np.float32)
    return ok, i, j, A, y.to_numpy()[i, j], M

def forecast(days, i, A, y, start, end, seeds=5, rows=("RIDGE", "GBM", "ENS"), rng=None):
    pr = {k: np.full(len(i), np.nan) for k in ("RIDGE", "GBM")}; D = days[i]; t = start
    if rng is not None:                                                                     # placebo: labels shuffled inside each day
        y = y.copy(); e = np.flatnonzero(np.diff(i)) + 1
        for s in np.split(np.arange(len(i)), e): y[s] = y[rng.permutation(s)]
    while t < end:
        n = min(t + pd.Timedelta(days=91), end); tr = (D <= t - pd.Timedelta(days=HOR + 8)) & np.isfinite(y); te = (D >= t) & (D < n)
        if te.any():
            Z = np.nan_to_num(A); pr["RIDGE"][te] = Ridge(alpha=1000).fit(Z[tr], y[tr]).predict(Z[te]); q = np.zeros(te.sum()); u = np.unique(i[tr])
            for s in range(seeds):
                k = np.isin(i, np.random.default_rng(s).choice(u, int(.7 * len(u)), replace=False)) & tr
                q += HGB(max_depth=3, max_iter=200, learning_rate=.03, min_samples_leaf=500, l2_regularization=10, early_stopping=False, random_state=s).fit(A[k], y[k]).predict(A[te]) / seeds
            pr["GBM"][te] = q
        t = n
    g = pd.DataFrame({"d": i, **pr}); rk = g.groupby("d")[["RIDGE", "GBM"]].rank(pct=True); pr["ENS"] = rk.mean(axis=1, skipna=False).to_numpy(); return pr

def portfolio(F, S, V, B, M, start, end, mult=1.0):
    P, fh = F["p"], F["f_hold"].fillna(0); g = pd.date_range(start, end, freq="D"); fl, fs = fh.clip(lower=ADV), (-fh).clip(lower=0); R, L_, S_, tos = [], [], [], []
    for k in range(HOR):
        old = pd.Series(dtype=float); ret, lg, sh = (np.zeros(len(g)) for _ in range(3))
        for a in range(k, len(g) - 1, HOR):
            d = g[a]; s = S.loc[d].dropna(); s = s[P.loc[d, s.index].notna()]; n = max(1, len(s) // 5); z = min(a + HOR, len(g) - 1); leg = []
            for idx in (s.nlargest(n).index, s.nsmallest(n).index):
                w = 1 / V.loc[d, idx]; w /= w.sum()
                for _ in range(5): w = w.clip(upper=max(.2, 1.01 / n)); w /= w.sum()
                leg.append((w, max(.1, float((w * B.loc[d, idx].fillna(1)).sum()))))
            (wl, bl), (ws, bs) = leg; q = bs / (bl + bs); w = pd.concat([wl * q, -ws * (1 - q)]); t = w.sub(old, fill_value=0).abs().sum(); tos.append(t)
            m = (M.loc[g[a]:g[z], w.index] / M.loc[d, w.index]).to_numpy(); ww = w.to_numpy(); ex = ww * m
            fee = np.where(ww > 0, fl.loc[g[a]:g[z - 1], w.index].to_numpy(), fs.loc[g[a]:g[z - 1], w.index].to_numpy()) * np.abs(ex[:-1])
            dl = np.diff(ex, axis=0) - fee; eq = 1 + np.concatenate([[0], np.cumsum(dl.sum(1))]) - COST * mult * t
            ret[a + 1:z + 1] = eq[1:] / np.concatenate([[1], eq[1:-1]]) - 1; lg[a + 1:z + 1] = dl[:, ww > 0].sum(1); sh[a + 1:z + 1] = dl[:, ww < 0].sum(1); old = pd.Series(ex[-1] / eq[-1], index=w.index)
        R.append(ret); L_.append(lg); S_.append(sh)
    return pd.Series(np.mean(R, 0), index=g), np.array(R), pd.Series(np.mean(L_, 0), index=g), pd.Series(np.mean(S_, 0), index=g), float(np.mean(tos))

def st(r):
    q = (1 + r).cumprod(); return dict(mo=round(100 * (q.iloc[-1] ** (30.4 / len(r)) - 1), 2), sharpe=round(float(r.mean() / r.std() * np.sqrt(365)), 2), dd=round(100 * float((1 - q / q.cummax()).max()), 1))

def g2():
    runs = pickle.loads((H.parent / "align4p/align4p_runs.pkl").read_bytes())
    return pd.concat([pd.Series(runs[s]["G2"]["eq"], index=pd.to_datetime(runs[s]["G2"]["t"], utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)], axis=1).mean(axis=1)

def wide(v, i, j, like):
    a = np.full(like.shape, np.nan); a[i, j] = v; return pd.DataFrame(a, index=like.index, columns=like.columns)

if __name__ == "__main__":
    mode = sys.argv[1]; F = frames(); X, U, V, B = build(F); ok, i, j, A, y, M = dataset(F, X, U, V); days = F["p"].index; res = {}
    print("rows", len(i), "coins", len(np.unique(j)), "features", A.shape[1], "first full day", days[np.flatnonzero(ok.sum(1).to_numpy() >= 30)[0]].date(), flush=True)
    if mode == "dev":
        pr = forecast(days, i, A, y, Y[0], Y[4]); G = g2()
        for row in ("RIDGE", "GBM", "ENS"):
            S = wide(pr[row], i, j, ok); r, clocks, lg, sh, to = portfolio(F, S, V, B, M, Y[0], Y[4]); yr = [st(r[(r.index > Y[k]) & (r.index <= Y[k + 1])]) for k in range(4)]
            ys = wide(y, i, j, ok); ic = S.rank(axis=1).corrwith(ys, axis=1).dropna(); c = float(pd.concat([r, G], axis=1).dropna().corr().iloc[0, 1])
            x2 = st(portfolio(F, S, V, B, M, Y[0], Y[4], 2.0)[0]); res[row] = dict(all=st(r), years=yr, corr_g2=round(c, 3), turnover_week=round(to, 2), ic=[round(float(ic[(ic.index >= Y[k]) & (ic.index < Y[k + 1])].mean()), 4) for k in range(4)],
                long_ann=round(36500 * lg.mean(), 1), short_ann=round(36500 * sh.mean(), 1), clocks_mo=[round(100 * (np.prod(1 + q) ** (30.4 / len(q)) - 1), 2) for q in clocks], cost2x=x2)
            res[row]["pass_before_placebo"] = bool(res[row]["all"]["sharpe"] >= 1 and sum(q["mo"] < 0 for q in yr) <= 1 and abs(c) < .3); print(row, json.dumps(res[row]), flush=True)
    elif mode == "placebo":
        for s in range(20):
            pr = forecast(days, i, A, y, Y[0], Y[4], seeds=1, rng=np.random.default_rng(1000 + s))
            for row in ("RIDGE", "GBM", "ENS"): res.setdefault(row, []).append(st(portfolio(F, wide(pr[row], i, j, ok), V, B, M, Y[0], Y[4])[0]))
            print(s, {k: v[-1] for k, v in res.items()}, flush=True)
    else:
        row = sys.argv[2]; pr = forecast(days, i, A, y, Y[4], END)
        for n, a, z in (("last_year", Y[4], Y[5]), ("unseen", Y[5], END)):
            r, _, lg, sh, _ = portfolio(F, wide(pr[row], i, j, ok), V, B, M, a, z); res[n] = dict(st(r), long_ann=round(36500 * lg.mean(), 1), short_ann=round(36500 * sh.mean(), 1)); print(row, n, res[n])
    (H / f"result_{'_'.join(sys.argv[1:])}.json").write_text(json.dumps(res, indent=1))
