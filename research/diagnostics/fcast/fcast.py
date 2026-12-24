"""Calibrated price forecast for the 5 majors (see PLAN.md).  fcast.py dev | final"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
from sklearn.linear_model import LogisticRegression
ROOT = Path(__file__).resolve().parents[3]; H = Path(__file__).resolve().parent
S = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]; HZ = {"1d": 6, "3d": 18, "7d": 42}; Q = np.array([.05, .1, .25, .5, .75, .9, .95])
T = lambda s: pd.Timestamp(s, tz="UTC"); Y = [T(f"{y}-09-24") for y in range(2021, 2027)]; END = T("2026-11-24"); REFIT = pd.date_range(Y[0], END, freq="91D"); BAR = pd.Timedelta(hours=4)

def candles():
    out = {}
    for s in S:
        d = pd.read_parquet(ROOT / f"data/raw/um_all_20261224/{s}_4h.parquet").drop_duplicates("open_time").set_index("open_time").sort_index()
        out[s] = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="4h"))[["open", "high", "low", "close"]].astype(float)
    return out

def weights():
    C = ROOT / "artifacts/research/engine_real"; r = lambda f: pd.read_parquet(C / f)[S]
    m = [r("member_A_O1_orders.parquet"), r("member_B_tv.parquet"), r("member_Aq_O1_orders.parquet"), r("member_Bq_tv.parquet"),
         pd.read_parquet(C / "members_v154.parquet").xs("D", axis=1, level=0)[S], r("members_quarterly_D.parquet")]
    i = m[0].index.union(m[2].index); m = [x.reindex(i).fillna(0.) for x in m]; return .8 * sum(m[:4]) / 4 + .2 * (m[4] + m[5]) / 2

def table(K, W):
    """One row per coin and closed bar. Index = open time of the last closed bar; every feature uses bars up to and including it; y_h is the future log return."""
    rows = []
    for s, d in K.items():
        c = np.log(d.close); r = c.diff(); hl = np.log(d.high / d.low); gk = (.5 * hl ** 2 - (2 * np.log(2) - 1) * np.log(d.close / d.open) ** 2).clip(lower=0)
        x = pd.DataFrame({"sym": s, "vol30": r.rolling(180, min_periods=150).std()})
        for n in (1, 6, 42, 180): x[f"v{n}"] = .5 * np.log(gk.rolling(n, min_periods=max(1, int(n * .8))).mean() + 1e-8)
        for n in (42, 180, 540): x[f"t{n}"] = (c - c.shift(n)) / (x.vol30 * np.sqrt(n))
        x["w"] = W[s].reindex(x.index) if s in W else np.nan
        for h in HZ.values(): x[f"y{h}"] = c.shift(-h) - c; x[f"rv{h}"] = np.log(np.sqrt(gk[::-1].rolling(h, min_periods=h).mean()[::-1].shift(-1)) + 1e-4)
        rows.append(x)
    return pd.concat(rows).rename_axis("t").reset_index().sort_values(["t", "sym"], ignore_index=True)

VF, DF = ["v1", "v6", "v42", "v180"], ["w", "t42", "t180", "t540"]
def fit_range(tr, h, kind):
    if kind == "R0": s = tr.vol30 * np.sqrt(h); par = {}
    else:
        X, y = tr[VF].to_numpy(), tr[f"rv{h}"].to_numpy(); mx = X.mean(0); Z = X - mx; b = np.linalg.solve(Z.T @ Z + np.eye(4), Z.T @ (y - y.mean())); par = dict(mx=mx.tolist(), b=b.tolist(), a=float(y.mean()))
        s = np.exp(par["a"] + Z @ b) * np.sqrt(h)
    par["q"] = np.quantile(tr[f"y{h}"] / s, Q).tolist(); return par
def scale(te, h, kind, p): return (te.vol30 * np.sqrt(h) if kind == "R0" else np.exp(p["a"] + (te[VF].to_numpy() - p["mx"]) @ np.array(p["b"])) * np.sqrt(h))
def fit_dir(tr, h, kind):
    y = (tr[f"y{h}"] > 0).to_numpy(); 
    if kind == "D0": return dict(p=float(y.mean()))
    f = DF[:1] if kind == "D1" else DF; X = tr[f].to_numpy(); sd = X.std(0); m = LogisticRegression(C=.1, max_iter=500).fit(X / sd, y); return dict(f=f, sd=sd.tolist(), b=m.coef_[0].tolist(), a=float(m.intercept_[0]), n=len(y))
def fit_mean(tr, h): z = tr[f"y{h}"] / (tr.vol30 * np.sqrt(h)); return dict(b=float((z * tr.w).sum() / (tr.w ** 2).sum()))
def prob(te, p): return np.full(len(te), p["p"]) if "p" in p else 1 / (1 + np.exp(-(p["a"] + (te[p["f"]].to_numpy() / p["sd"]) @ np.array(p["b"]))))

def walk(D, h, kinds, start, end, need):
    """Expanding walk-forward; a training target must end at least one day before the refit."""
    D = D.dropna(subset=need); out = []
    for i, a in enumerate(REFIT):
        b = min(REFIT[i + 1] if i + 1 < len(REFIT) else end, end)
        if a < start or a >= end: continue
        te = D[(D.t >= a) & (D.t < b)]; tr = D[(D.t + (h + 1) * BAR <= a - pd.Timedelta(days=1)) & D[f"y{h}"].notna() & D[f"rv{h}"].notna()]; te = te[te[f"y{h}"].notna()]
        if len(te) == 0: continue
        o = te[["t", "sym", f"y{h}"]].rename(columns={f"y{h}": "y"}).copy()
        for k in kinds:
            if k[0] == "R":
                p = fit_range(tr, h, k); s = np.asarray(scale(te, h, k, p))
                for j, q in enumerate(Q): o[f"{k}_{j}"] = s * p["q"][j]
            elif k == "E1": o["z"] = o.y / (te.vol30 * np.sqrt(h)); o["E1"] = te.w * fit_mean(tr, h)["b"]
            else: o[k] = prob(te, fit_dir(tr, h, k))
        out.append(o)
    return pd.concat(out, ignore_index=True)

def pin(o, k): e = o.y.to_numpy()[:, None] - o[[f"{k}_{j}" for j in range(len(Q))]].to_numpy(); return np.maximum(Q * e, (Q - 1) * e).mean(1)
def cov(o, k, a=1, b=5): return float(((o.y >= o[f"{k}_{a}"]) & (o.y <= o[f"{k}_{b}"])).mean())
def boot(o, d, n=2000, block="14D"):
    g = pd.DataFrame({"b": (o.t - o.t.min()) // pd.Timedelta(block), "d": d, "n": 1.}).groupby("b").sum().to_numpy(); r = np.random.default_rng(0); i = r.integers(0, len(g), (n, len(g))); return np.quantile(g[i, 0].sum(1) / g[i, 1].sum(1), [.05, .5, .95])
def years(o, f, ys): return [round(f(o[(o.t >= Y[a]) & (o.t < Y[a + 1])]), 4) for a in ys]

def rng_report(o, ys, ks=("R0", "R1")):
    r = {k: dict(pin_bp=round(1e4 * pin(o, k).mean(), 2), cov80=round(cov(o, k), 3), cov90=round(cov(o, k, 0, 6), 3), width80_pct=round(100 * float((o[f"{k}_5"] - o[f"{k}_1"]).mean()), 2)) for k in ks}
    for k in ks: r[k]["pin_y"] = years(o, lambda q: 1e4 * pin(q, k).mean(), ys); r[k]["cov80_y"] = years(o, lambda q: cov(q, k), ys)
    return r
def dir_report(o, ys, ks=("D1", "D2")):
    y = (o.y > 0).astype(float); r = {"up_rate": round(y.mean(), 3)}
    for k in ks:
        d = (o.D0 - y) ** 2 - (o[k] - y) ** 2; b0 = ((o.D0 - y) ** 2).mean(); lo, _, hi = boot(o, d); sk = lambda q: float((((q.D0 - (q.y > 0)) ** 2).mean() - ((q[k] - (q.y > 0)) ** 2).mean()) / ((q.D0 - (q.y > 0)) ** 2).mean())
        edge = (o[k] - .5).abs() > .05
        r[k] = dict(skill_pct=round(100 * d.mean() / b0, 2), ci90_pct=[round(100 * lo / b0, 2), round(100 * hi / b0, 2)], skill_y=[round(100 * v, 2) for v in years(o, sk, ys)], hit=round(float(((o[k] > .5) == (y > 0)).mean()), 3), hit_base=round(float(((o.D0 > .5) == (y > 0)).mean()), 3),
                    share_confident=round(float(edge.mean()), 3), hit_confident=round(float(((o[k] > .5) == (y > 0))[edge].mean()), 3) if edge.any() else None, p_range=[round(float(o[k].quantile(q)), 3) for q in (.05, .95)])
    return r

def mean_report(o, ys):
    d = o.z ** 2 - (o.z - o.E1) ** 2; b0 = float((o.z ** 2).mean()); lo, _, hi = boot(o, d); big = o.E1.abs() > o.E1.abs().quantile(.8); g = np.sign(o.E1) * o.y
    return dict(r2_pct=round(100 * d.mean() / b0, 3), ci90_pct=[round(100 * lo / b0, 3), round(100 * hi / b0, 3)], r2_y=years(o, lambda q: 100 * float((q.z ** 2 - (q.z - q.E1) ** 2).mean() / (q.z ** 2).mean()), ys), corr=round(float(o.z.corr(o.E1)), 3),
                strongest_fifth=dict(mean_move_pct=round(100 * float(g[big].mean()), 2), hit=round(float((g[big] > 0).mean()), 3)), rest=dict(mean_move_pct=round(100 * float(g[~big].mean()), 2), hit=round(float((g[~big] > 0).mean()), 3)))

if __name__ == "__main__":
    K, W = candles(), weights(); res = {}
    if sys.argv[1] == "dev": K = {s: d[d.index < Y[4]] for s, d in K.items()}; W = W[W.index < Y[4]]
    D = table(K, W)
    if sys.argv[1] == "dev":   # causality: cut the data at one bar, features of that bar must not change
        cut = T("2024-03-10 08:00"); X = table({s: d[d.index <= cut] for s, d in K.items()}, W[W.index <= cut]); f = ["vol30"] + VF + DF; a, b = (z[z.t == cut].set_index("sym")[f] for z in (D, X)); print("causal max diff", float((a - b).abs().max().max()), "rows", len(b))
    for n, h in HZ.items():
        if sys.argv[1] == "dev":
            R = walk(D, h, ("R0", "R1"), Y[0], Y[4], ["vol30"] + VF); G = walk(D, h, ("D0", "D1", "D2"), Y[1] , Y[4], ["vol30"] + DF); G = G[G.t >= Y[1]]
            M = walk(D, h, ("E1",), Y[1], Y[4], ["vol30", "w"]); res[n] = dict(range=rng_report(R, range(4)), direction=dir_report(G, range(1, 4)), mean=mean_report(M, range(1, 4)))
        else:
            R = walk(D, h, ("R0", "R1"), Y[4], END, ["vol30"] + VF); last = R.t < Y[5]
            res[n] = dict(range_last=rng_report(R[last], [4]), range_unseen=rng_report(R[~last], []))
        print(n, json.dumps(res[n], indent=None), flush=True)
    (H / f"result_{sys.argv[1]}.json").write_text(json.dumps(res, indent=1))
