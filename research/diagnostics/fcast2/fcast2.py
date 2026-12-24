"""fcast2.py ranges | direction | final_ranges ROW   (see PLAN.md)"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier as HC, HistGradientBoostingRegressor as HR
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
H = Path(__file__).resolve().parent; sys.path += [str(H.parent / "fcast"), str(H.parent / "xsml")]
import fcast as f
Y, REFIT, BAR, Q = f.Y, f.REFIT, f.BAR, f.Q

def table(K, vol):
    D = f.table(K, pd.DataFrame()).set_index(["t", "sym"]); out = []
    for s, d in K.items():
        x = D.xs(s, level="sym").copy(); r = np.log(d.close).diff(); n = d.index
        for k in (1, 6, 42): x[f"s{k}"] = r.rolling(k).sum() / (x.vol30 * np.sqrt(k))
        x["vr"] = np.log((vol[s].rolling(6).mean() + 1) / (vol[s].rolling(180, min_periods=150).mean() + 1)); 
        for h in range(4, 24, 4): x[f"h{h}"] = (n.hour == h).astype(float)
        we = pd.Series((n.dayofweek >= 5).astype(float), n)
        for h in f.HZ.values(): x[f"we{h}"] = np.mean([((n + BAR * j).dayofweek >= 5) for j in range(1, h + 1)], axis=0)     # calendar only
        out.append(x.assign(sym=s))
    D = pd.concat(out).reset_index(); g = D.groupby("t")
    for k in (1, 6, 42):
        D[f"m{k}"] = g[f"v{k}"].transform("mean"); D[f"b{k}"] = D.t.map(D[D.sym == "BTCUSDT"].set_index("t")[f"v{k}"])
    return D.sort_values(["t", "sym"], ignore_index=True)
def cols(h): return f.VF + [f"{p}{k}" for p in "smb" for k in (1, 6, 42)] + ["vr", f"we{h}"] + [f"h{k}" for k in range(4, 24, 4)]

def ranges(D, h, start, end, rows=("R1", "R2", "R3")):
    F = cols(h); D = D.dropna(subset=F + ["vol30"]); out = []; tgt = f"rv{h}"
    for i, a in enumerate(REFIT):
        b = min(REFIT[i + 1] if i + 1 < len(REFIT) else end, end)
        if a < start or a >= end: continue
        te = D[(D.t >= a) & (D.t < b) & D[f"y{h}"].notna()]; tr = D[(D.t + (h + 1) * BAR <= a - pd.Timedelta(days=1)) & D[f"y{h}"].notna() & D[tgt].notna()]
        if te.empty: continue
        o = te[["t", "sym"]].assign(y=te[f"y{h}"]); p = f.fit_range(tr, h, "R1"); s1, e1 = np.asarray(f.scale(tr, h, "R1", p)), np.asarray(f.scale(te, h, "R1", p))
        for k in rows:
            if k == "R1": a1, a2 = s1, e1
            elif k == "R2": z = StandardScaler().fit(tr[F]); m = Ridge(alpha=10).fit(z.transform(tr[F]), tr[tgt]); a1, a2 = (np.exp(m.predict(z.transform(w[F]))) * np.sqrt(h) for w in (tr, te))
            else:
                m = HR(max_depth=4, max_iter=200, learning_rate=.03, min_samples_leaf=500, l2_regularization=10, early_stopping=False, random_state=0).fit(tr[F], tr[tgt] - np.log(s1 / np.sqrt(h)))
                a1, a2 = s1 * np.exp(m.predict(tr[F])), e1 * np.exp(m.predict(te[F]))
            q = np.quantile(tr[f"y{h}"] / a1, Q)
            for j in range(len(Q)): o[f"{k}_{j}"] = a2 * q[j]
        out.append(o)
    return pd.concat(out, ignore_index=True)

def panel():
    import model as m
    F = m.frames(); C = F["close"]; have = C.notna(); run = (~have).astype(int).rolling(6, min_periods=1).sum() >= 6; age = have.astype(int).cumsum(); age = age - age.where(run).ffill().fillna(0)
    C0 = C.ffill(limit=5); L = np.log(C0); r = L.diff().where(age > 1); v = r.rolling(30, min_periods=25).std(); qv = F["qv"].rolling(30, min_periods=25).median(); need = lambda x, k: x.where(age > k)
    U = (age >= 60) & have & F["qv"].gt(0) & v.gt(.002) & qv.notna(); U = U & (qv.where(U).rank(axis=1, ascending=False) <= 60); mk = r.where(U).mean(axis=1); ks = (1, 3, 7, 14, 28, 60, 90)
    ts = F["tb"] / F["qv"].replace(0, np.nan); fs = F["f_sig"].where(have); q7 = F["qv"].rolling(7, min_periods=6)
    X = {f"r{k}": need(L - L.shift(k), k) / (v * np.sqrt(k)) for k in ks}
    X |= {"volr": np.log(r.rolling(7, min_periods=6).std() / v + 1e-3), "hi": (L - np.log(F["high"].rolling(90, min_periods=60).max())) / v, "lo": (L - np.log(F["low"].rolling(90, min_periods=60).min())) / v, "skew": r.rolling(30, min_periods=25).skew(),
          "tk": ts.rolling(7, min_periods=6).mean() - ts.rolling(30, min_periods=25).mean(), "f7": fs.rolling(7, min_periods=5).mean(), "f30": fs.rolling(30, min_periods=20).mean(), "qvr": np.log((q7.mean() + 1) / (qv + 1))}
    ML = mk.cumsum(); mv = mk.rolling(30, min_periods=25).std(); one = lambda s: pd.DataFrame(np.repeat(s.to_numpy()[:, None], C.shape[1], 1), C.index, C.columns)
    X |= {f"mk{k}": one((ML - ML.shift(k)) / (mv * np.sqrt(k))) for k in ks} | {f"btc{k}": one(X[f"r{k}"]["BTCUSDT"]) for k in ks}
    X |= {"mvr": one(np.log(mk.rolling(7, min_periods=6).std() / mv)), "breadth": one((L > L.shift(28)).where(U).mean(axis=1)), "mf": one(X["f7"].where(U).mean(axis=1))}
    P = np.log(F["p"]); return {k: x.shift(1) for k, x in X.items()}, U.shift(1).fillna(False).astype(bool) & P.notna(), P

def direction():
    X, U, P = panel(); i, j = np.where(U.to_numpy()); A = np.column_stack([x.to_numpy()[i, j] for x in X.values()]); A = np.clip(np.nan_to_num(A, posinf=0, neginf=0), -20, 20).astype(np.float32); day = U.index[i]; maj = np.isin(np.array(U.columns)[j], f.S)
    w = 1 / np.bincount(i)[i]; print("rows", len(i), "features", A.shape[1], "coins", len(np.unique(j)), flush=True); res = {}
    for n, h in (("1d", 1), ("3d", 3), ("7d", 7)):
        y = (P.ffill(limit=7).shift(-h) - P).to_numpy()[i, j]; pr = {k: np.full(len(i), np.nan) for k in ("D0", "P1", "P2")}
        for q, a in enumerate(REFIT):
            if a >= Y[4]: break
            b = min(REFIT[q + 1], Y[4]); tr = (day + pd.Timedelta(days=h + 1, hours=4) <= a) & np.isfinite(y); te = (day >= a) & (day < b) & maj & np.isfinite(y); t = (y > 0)
            pr["D0"][te] = t[tr & maj].mean(); z = StandardScaler().fit(A[tr]); pr["P1"][te] = LogisticRegression(C=.01, max_iter=300).fit(z.transform(A[tr]), t[tr], sample_weight=w[tr] * 60).predict_proba(z.transform(A[te]))[:, 1]
            pr["P2"][te] = HC(max_depth=3, max_iter=200, learning_rate=.03, min_samples_leaf=1000, l2_regularization=10, early_stopping=False, random_state=0).fit(A[tr], t[tr], sample_weight=w[tr]*60).predict_proba(A[te])[:, 1]
        o = pd.DataFrame({"t": day, "y": y, **pr}).dropna().reset_index(drop=True); res[n] = f.dir_report(o, range(4), ("P1", "P2")); print(n, len(o), json.dumps(res[n]), flush=True)
    return res

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "direction": res = direction()
    else:
        last = mode != "ranges"; stop = f.END if last else Y[4]; K = {s: d[d.index < stop + pd.Timedelta(days=8 * last)] for s, d in f.candles().items()}
        V = {s: pd.read_parquet(f.ROOT / f"data/raw/um_all_20261224/{s}_4h.parquet").drop_duplicates("open_time").set_index("open_time").quote_volume.astype(float).reindex(K[s].index) for s in f.S}
        D = table(K, V); res = {}
        if not last:
            c = f.T("2024-03-10 08:00"); X = table({s: d[d.index <= c] for s, d in K.items()}, {s: v[v.index <= c] for s, v in V.items()}); g = list(dict.fromkeys(sum((cols(h) for h in f.HZ.values()), []))); A, B = (z[z.t == c].set_index("sym")[g] for z in (D, X)); print("causal max diff", float((A - B).abs().max().max()), len(B))
        for n, h in f.HZ.items():
            if not last: o = ranges(D, h, Y[0], Y[4]); res[n] = f.rng_report(o, range(4), ("R1", "R2", "R3"))
            else: ks = ("R1", sys.argv[2]); o = ranges(D, h, Y[4], f.END, ks); u = o.t < Y[5]; res[n] = dict(last=f.rng_report(o[u], [4], ks), unseen=f.rng_report(o[~u], [], ks))
            print(n, json.dumps(res[n]), flush=True)
    (H / f"result_{'_'.join(sys.argv[1:])}.json").write_text(json.dumps(res, indent=1))
