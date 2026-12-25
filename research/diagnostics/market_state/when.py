"""PLAN.md: when after the decision does the fresh part of the share (share now less share of the bar before) earn, on 1m candles; and do the stamps of the price sources line up?"""
import gc
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; src = (R / "research/diagnostics/trader/data.py").read_text(encoding="utf-8"); ns = {"__file__": str(R / "research/diagnostics/trader/data.py")}; import sys; sys.argv = ["x"]; exec(compile(src[:src.index("FT, MK = []")], "d", "exec"), ns)
Z = np.load(R / "artifacts/kaggle_trader2/data/bars.npz"); A = Z["anchors"]; k = (Z["coin"] < 5) & Z["have"] & (Z["T"] >= A[0]) & (Z["T"] < A[4]); D = pd.DataFrame({c: Z[c][k] for c in ("T", "coin", "clock", "real", "ret", "sig")}); D["m1"], D["m6"] = Z["dir"][k, 20].astype(float), Z["dir"][k, 21].astype(float); D = D.merge(pd.read_parquet(Path(__file__).parent / "trend.parquet"), on=["T", "coin", "clock"], how="left").sort_values(["coin", "clock", "T"]).reset_index(drop=True); D["yr"] = np.searchsorted(A, D["T"], side="right") - 1
D["p"] = np.clip(1 + .25 * (D.GB + D.GB2), 0, 1.5).fillna(1.); D["new"] = D.p - D.groupby(["coin", "clock"]).p.shift(1).fillna(1.); hz = (1, 5, 15, 30, 60, 120, 180, 240); b0 = ns["b0"]; X = np.full((len(D), len(hz)), np.nan); mk = {c: [] for c in range(4)}
for si, s in enumerate(ns["names"][:5]):
    m = ns["load"](s); o = m["open"].to_numpy("float64"); j = np.flatnonzero(D.coin == si); i = D["T"].to_numpy()[j] - b0
    for h_, h in enumerate(hz): X[j, h_] = o[i + h] / o[i] - 1
    for c in range(4): T, op, sg, *_, r = ns["bars"](m, c); mk[c].append(pd.Series((pd.Series(op).pct_change(fill_method=None) / sg).to_numpy(), T))
    print(s, "return of the bar agrees with the 1m candles:", bool(np.nanmax(np.abs(X[j, -1] - D.ret.to_numpy()[j])) < 1e-4), flush=True); del m, o; gc.collect()
q = [np.nanmax(np.abs(np.clip(pd.concat(mk[c], axis=1).mean(axis=1).reindex(D["T"][D.clock == c]).to_numpy(), -6, 6) - D.m1[D.clock == c].to_numpy())) for c in range(4)]; print("majors' last bar uses opens up to T only, largest difference", np.round(q, 3))
day = D["T"] // 1440
def row(tag, w):
    z = []
    for h_, h in enumerate(hz): e = (100 * w * X[:, h_] / 4).groupby(day).sum(); z.append(f"{h} min {e.sum():+.1f} (t {e.sum() / np.sqrt((e ** 2).sum()):+.1f})")
    print(tag, "| ".join(z))
row("fresh part, all years   ", D.real * D.new)
for a in range(4): row(f"fresh part, {2021 + a}         ", (D.real * D.new).where(D.yr == a, 0.))
row("whole share less 1      ", D.real * (D.p - 1)); st = D.new.abs(); print("mean size of the change per bar", round(float(st.mean()), 3), "of the share", round(float((D.p - 1).abs().mean()), 3), "| share of bars that carry half of the squared change", round(float((np.cumsum(np.sort(st ** 2)[::-1]) < .5 * (st ** 2).sum()).mean()), 3))
f = (100 * D.real * D.new * D.ret / 4); e = f.groupby(day).sum().sort_values(ascending=False); print("fresh part: total", round(f.sum(), 1), "ten best days", e.head(10).round(1).to_dict(), "ten worst", round(float(e.tail(10).sum()), 1)); g = f.groupby([D.yr, D.coin]).sum().unstack().round(1); print("by year and coin\n", g.to_string()); print("by clock", f.groupby(D.clock).sum().round(1).to_dict())
sd = np.sign(D.real); print("next bar on last bar of the majors, all bars: correlation", round(float(np.corrcoef(D.m1, D.ret / D.sig)[0, 1]), 4), "| with the side", round(float(np.corrcoef(D.m1 * sd, sd * D.ret / D.sig)[0, 1]), 4))
u = lambda x: pd.to_datetime(x, utc=True); c = pd.read_parquet(R / "data/raw/coinbase_20260925/BTC-USD_1h.parquet"); b = pd.read_parquet(R / "data/raw/ma_ribbon_20260924/klines_1h.parquet", columns=["open_time", "close"]); c, b = (np.log(pd.Series(x.close.to_numpy(float), u(x.open_time))).diff()["2021-09":"2025-08"] for x in (c, b)); print("Coinbase hour against Binance hour, shifted by -1 0 +1 h:", [round(float(c.corr(b.shift(x))), 3) for x in (-1, 0, 1)])
d = pd.read_parquet(R / "data/raw/dvol_20260924/dvol_hourly.parquet", columns=["ts_utc", "avail_utc"]); print("DVOL stamp to availability", (u(d.avail_utc) - u(d.ts_utc)).value_counts().head(2).to_dict())
