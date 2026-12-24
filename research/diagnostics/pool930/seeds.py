"""PLAN.md, seed noise of the book forecaster (built from pool930.py)."""
import gc, importlib.util, json, sys, numpy as np, pandas as pd
from pathlib import Path
from sklearn.ensemble import HistGradientBoostingRegressor
H = Path(__file__).resolve().parent; R = H.parents[2]; RD = R / "research/parallel/rounds/parallel-20260906-r2"; D = R / "data/raw/um_all_20261224"
s = importlib.util.spec_from_file_location("v316", RD / "v316/v316_pooled_universe_book_member.py"); p = importlib.util.module_from_spec(s); s.loader.exec_module(p); log = lambda x: print(x, flush=True)
v144 = p._load("v144_u", RD / "v144/v144_deploy_v3.py"); ext = v144.v115.v114.v113; ext.cb_bars = v144.v115.v114.cb_bars_ext; ext.v92.load_asset = ext.load_asset_ext; v92, v94 = ext.v92, ext.v94
majors = v92.build(); btc = majors[majors.sym == "BTCUSDT"].set_index("t")[["ret42", "ret180", "rib", "snr42"]].add_prefix("btc_"); v = pd.read_csv(R / "data/raw/um_universe_20260930/volume_2020_12.csv"); uni = list(v[(v.days >= 28) & ~v.symbol.isin(v92.SYMS)].sort_values("quote_volume_usd", ascending=False).symbol)
feats = [c for c in majors.columns if c not in ("y", "t", "open", "sym", "bar") and not c.startswith("y")]; Y = [f"y{h}" for h in v94.HORIZONS]
def shrink(z): z[feats + [c for c in Y if c in z]] = z[feats + [c for c in Y if c in z]].astype("float32"); return z
def one(sym, b, d, f, thin):
    x, y = v92.features(b, d, f); x["asset"] = 5; x["y"] = y; x["t"] = b["open_time"].to_numpy(); x["open"] = b["open"].to_numpy(); x["sym"] = sym; x["bar"] = np.arange(len(b)); x = v94.add_targets(x.join(btc, on="t"))
    if thin: x = x[(x.bar >= 180) & (x.bar % 3 == 0)]
    return shrink(x[feats + Y + ["t", "sym"]])
rows = []
for q in uni:
    try: b, d, f = p.alt_asset(q)
    except Exception as e: log(f"skip {q}: {e}"); continue
    if len(b) >= 600: rows.append(one(q, b, d, f, False))
old = pd.concat(rows, ignore_index=True); log(f"old alts {old.sym.nunique()} {len(old)}"); trad = set(pd.read_parquet(R / "data/raw/newsources_20261224/tradfi_list.parquet").s); STAB = {"USDCUSDT", "BUSDUSDT", "TUSDUSDT", "FDUSDUSDT", "USDPUSDT", "DAIUSDT", "BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT", "ALLUSDT", "PAXGUSDT", "XAUTUSDT", "XAUUSDT", "XAGUSDT", "BTCSTUSDT"}
rows = []; bad = 0
for g in sorted(D.glob("*USDT_4h.parquet")):
    q = g.name[:-11]
    if q in uni or q in v92.SYMS or q in trad or q in STAB: continue
    b = pd.read_parquet(g).drop_duplicates("open_time").sort_values("open_time"); b = b[b.volume > 0].rename(columns={"trades": "num_trades", "taker_base": "taker_buy_volume", "taker_quote": "taker_buy_quote_volume"}).reset_index(drop=True)
    if len(b) < 400: continue
    b["close_time"] = b.open_time + pd.Timedelta(hours=4) - pd.Timedelta(milliseconds=1); d = b.set_index("open_time").resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().reset_index(); d["close_time"] = d.open_time + pd.Timedelta(days=1) - pd.Timedelta(milliseconds=1)
    try:
        f = pd.read_parquet(D / f"{q}_funding.parquet"); c = [k for k in f.columns if "rate" in k.lower()][0]; t = [k for k in f.columns if "time" in k.lower()][0]; f = pd.DataFrame({"fundingTime": pd.to_datetime(f[t], utc=True).astype("datetime64[ns, UTC]"), "fundingRate": f[c].astype(float)}).sort_values("fundingTime")
    except FileNotFoundError: f = pd.DataFrame({"fundingTime": pd.to_datetime([], utc=True), "fundingRate": []})
    try: rows.append(one(q, b, d, f, True))
    except Exception as e: bad += 1; log(f"skip {q}: {type(e).__name__} {e}")
new = pd.concat(rows, ignore_index=True); del rows; gc.collect(); log(f"added coins {new.sym.nunique()} rows {len(new)} skipped {bad}; share of missing inputs old / new {old[feats].isna().mean().mean():.3f} / {new[feats].isna().mean().mean():.3f}")
maj = shrink(v94.add_targets(majors)); out = {"ic": {}, "rows": {}}; books = {}
MAC = False
if MAC:
    z = {}
    for n in ("spy", "qqq", "gld", "dxy", "vix", "tnx"):
        q = pd.read_csv(R / f"data/raw/macro_20260924/{n}.csv"); c = [k for k in q.columns if k.lower() in ("adj_close", "adjclose", "adj close")] or [k for k in q.columns if k.lower() == "close"]; q = pd.Series(q[c[0]].astype(float).to_numpy(), pd.to_datetime(q[q.columns[0]], utc=True).dt.floor("D")).dropna(); q = q[~q.index.duplicated()]; l = np.log(q); sd = l.diff().rolling(60, min_periods=40).std()
        for k in (5, 21): z[f"m_{n}{k}"] = l.diff(k) / (sd * k ** .5)
        if n == "vix": z["m_vixrel"] = q / q.rolling(60, min_periods=40).mean()
    Z = pd.DataFrame(z).ffill(); Z.index = Z.index + pd.Timedelta(days=1); Z = Z.resample("4h").ffill().astype("float32")
    # the last calendar day runs to its end; weekends carry Friday's value
    for x in (maj, old, new):
        J = Z.reindex(pd.DatetimeIndex(x["t"]) + pd.Timedelta(hours=4), method="ffill")
        for c in Z.columns: x[c] = J[c].to_numpy()
    feats = feats + list(Z.columns); log(f"macro columns {len(Z.columns)}, missing in the majors {maj[Z.columns].isna().mean().mean():.3f}")
if "check" in sys.argv: log(new[feats].describe().loc[["mean", "std"]].T.join(old[feats].describe().loc[["mean", "std"]].T, rsuffix="_old").round(3).to_string()); sys.exit()
P5 = {}
for name in ("POOL", "P930"):
    for a in p.DEV:
        a0 = pd.Timestamp(a, tz="UTC"); cut = a0 - pd.Timedelta(hours=4 * v94.EMBARGO_BARS); te = maj[(maj.t >= a0) & (maj.t < a0 + pd.Timedelta(days=365))]; pr = np.zeros((5, len(te)))
        for h in v94.HORIZONS:
            lim = cut - pd.Timedelta(hours=4 * (h + 1)); src = [maj, old] + ([new] if name != "POOL" else []); tr = pd.concat([z.loc[(z.t < lim) & z[f"y{h}"].notna(), feats + [f"y{h}"]] for z in src], ignore_index=True)
            for sd in range(5):
                m = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=400, min_samples_leaf=300, l2_regularization=1., random_state=sd); m.fit(tr[feats], tr[f"y{h}"]); pr[sd] += m.predict(te[feats]) / len(v94.HORIZONS); log(f"{name} {a} h{h} seed {sd} trees {m.n_iter_}")
            del tr; gc.collect()
        for k, q in [(f"{name}_s{i}", pr[i]) for i in range(5)] + [(f"{name}5", pr.mean(axis=0))]: P5.setdefault(k, []).append(te[["sym", "t"]].assign(pred=q, y42=te.y42))
for k, o in P5.items():
    out["ic"][k] = [round(float(z[["pred", "y42"]].corr(method="spearman").iloc[0, 1]), 4) for z in o]; o = pd.concat(o, ignore_index=True); books[k] = v94.weights_ls(majors.merge(o[["sym", "t", "pred"]], on=["sym", "t"]), True); books[k].to_parquet(H / f"book_{k}.parquet")
del old, new; gc.collect(); v310 = p._load("v310_u", RD / "v310/v310_manual_book_robust_evolution.py"); v310.init_worker(); W0 = v310.W; base = sum(dict(wA=2, wB=2, wD=1)[n] * W0["grp"][n] for n in ("wA", "wB", "wD")) / 5
for name, W in books.items():
    mix = .8 * base + .2 * W.reindex(W0["idx"]).ffill().fillna(0.)[W0["cols"]].to_numpy(float); W0["grp"]["wP"] = 6 * mix - (2 * W0["grp"]["wA"] + 2 * W0["grp"]["wB"] + W0["grp"]["wD"]); r = v310.run_genome(v310.encode(dict(target=.25, cap=2., wP=1)))
    out["rows"][name] = dict(dev4=v310.metrics(r, [0, 1, 2, 3]), F=round(v310.fitness(r, [0, 1, 2, 3]), 4), years=[v310.metrics(r, [y])["R"] for y in range(4)]); log(f"blend {name} {json.dumps(out['rows'][name], default=float)}")
(H / "result_seeds.json").write_text(json.dumps(out, indent=1, default=float))
