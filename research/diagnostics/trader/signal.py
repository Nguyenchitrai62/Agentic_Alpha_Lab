"""PLAN.md, generation 2: walk-forward quarterly forecasts of v316's pooled model for every coin -> artifacts/trader_teacher.parquet (t = open of the 4 h bar whose close makes the forecast known)."""
import importlib.util, sys, time
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
R = Path(__file__).resolve().parents[3]; RD = R / "research/parallel/rounds/parallel-20260906-r2"; T0 = time.time(); s_ = importlib.util.spec_from_file_location("v316", RD / "v316/v316_pooled_universe_book_member.py"); u = importlib.util.module_from_spec(s_); s_.loader.exec_module(u)
v144 = u._load("v144_u", RD / "v144/v144_deploy_v3.py"); ext = v144.v115.v114.v113; ext.cb_bars = v144.v115.v114.cb_bars_ext; ext.v92.load_asset = ext.load_asset_ext; v92, v94 = ext.v92, ext.v94
maj = v92.build(); btc = maj[maj.sym == "BTCUSDT"].set_index("t")[["ret42", "ret180", "rib", "snr42"]].add_prefix("btc_"); v = pd.read_csv(R / "data/raw/um_universe_20260930/volume_2020_12.csv"); uni = list(v[(v.days >= 28) & ~v.symbol.isin(v92.SYMS)].sort_values("quote_volume_usd", ascending=False).symbol); rows = []
for s in uni:
    try: b, d, f = u.alt_asset(s)
    except Exception as e: print("skip", s, str(e)[:60]); continue
    if len(b) < 600: continue
    x, y = v92.features(b, d, f); x["asset"], x["y"], x["t"], x["open"], x["sym"], x["bar"] = 5, y, b["open_time"].to_numpy(), b["open"].to_numpy(), s, np.arange(len(b)); rows.append(x.join(btc, on="t"))
p = v94.add_targets(pd.concat([maj, *rows], ignore_index=True)); del rows; feats = [c for c in maj.columns if c not in ("y", "t", "open", "sym", "bar") and not c.startswith("y")]; im = p.sym.isin(v92.SYMS).to_numpy(); X = p[feats].to_numpy("float32"); t = p.t; bar = p.bar.to_numpy(); print("rows", len(p), "coins", p.sym.nunique(), "features", len(feats), f"{time.time() - T0:.0f}s", flush=True)
Q = list(pd.date_range("2020-10-01", "2026-07-01", freq="QS", tz="UTC")) + [pd.Timestamp("2026-09-24", tz="UTC")]; out = []
for a, b in zip(Q[:-1], Q[1:]):
    cut = a - pd.Timedelta(hours=4 * v94.EMBARGO_BARS); te = np.flatnonzero((t >= a) & (t < b)); pr = np.zeros(len(te))
    for h in v94.HORIZONS:
        y = p[f"y{h}"].to_numpy(); tr = np.flatnonzero((t + pd.Timedelta(hours=4 * (h + 1)) < cut).to_numpy() & np.isfinite(y) & (im | (bar % 3 == 0))); m = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=400, min_samples_leaf=300, l2_regularization=1., random_state=0).fit(X[tr], y[tr]); pr += m.predict(X[te]) / 3
    q = p.iloc[te][["sym", "t", "rib", "y42"]].copy(); q["pred"] = pr; out.append(q); c = lambda g: round(float(g[["pred", "y42"]].corr(method="spearman").iloc[0, 1]), 3); print(a.date(), "train", len(tr), *(["rank correlation majors", c(q[q.sym.isin(v92.SYMS)]), "alts", c(q[~q.sym.isin(v92.SYMS)])] if b < pd.Timestamp("2025-09-24", tz="UTC") else []), f"{time.time() - T0:.0f}s", flush=True)
o = pd.concat(out).sort_values(["sym", "t"]); lo = (o.pred.clip(lower=0) / .5).clip(upper=1).where(o.rib != -1, 0.); sh = ((-o.pred).clip(lower=0) / .5).clip(upper=1).where(o.rib != 1, 0.); o["signal"] = (lo - sh).where(o.t.dt.hour == 0); o["signal"] = o.groupby("sym").signal.ffill().fillna(0.); o[["sym", "t", "pred", "signal"]].to_parquet(R / "artifacts/trader_teacher.parquet"); print("saved", len(o), o.sym.nunique(), f"{time.time() - T0:.0f}s")
