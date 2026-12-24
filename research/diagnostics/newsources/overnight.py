"""O1 / O2 on Yahoo daily opens and closes (PLAN.md). overnight.py sel | conf"""
import sys, json, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; d = pd.read_parquet(R / "data/raw/newsources_20261224/yahoo.parquet"); d["day"] = d.date.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None); d = d.drop_duplicates(["s", "day"])
O, C, A = (d.pivot(index="day", columns="s", values=k) for k in ("open", "close", "adj")); V = d.pivot(index="day", columns="s", values="volume")
day = C / O - 1; tot = A / A.shift(1) - 1; on = (1 + tot) / (1 + day) - 1                      # overnight = close d-1 -> open d, dividends and splits included; intraday = open d -> close d
bad = (on.abs() > .5) | (day.abs() > .5) | ((C * V) < 5e6); on, day = on.mask(bad), day.mask(bad)
sig = (on - day).rolling(60, min_periods=50).mean().shift(1)                                      # known at the close of d-1, where the overnight position is opened
def weights(z):
    n = z.notna().sum(axis=1); k = (n * .2).round().clip(lower=1); r = z.rank(axis=1, method="first"); top = r.gt(n - k, axis=0); bot = r.le(k, axis=0); return (top.div(2 * k, axis=0) - bot.div(2 * k, axis=0)).where(n >= 40, 0).fillna(0)
def st(x): x = x[x.index >= x.index[0]]; e = (1 + x).cumprod(); return dict(mo=round(100 * (e.iloc[-1] ** (21 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 252 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1))
W = weights(sig); lo, hi = ("2010-01-01", "2023-12-31") if sys.argv[1] == "sel" else ("2024-01-01", "2025-12-31"); cut = lambda x: x[(x.index >= lo) & (x.index <= hi)]; out = {}
g_on, g_day = (W * on.fillna(0)).sum(axis=1), (-W * day.fillna(0)).sum(axis=1); lg = (W.clip(lower=0) * on.fillna(0)).sum(axis=1); sh = (W.clip(upper=0) * on.fillna(0)).sum(axis=1); act = W.abs().sum(axis=1)
print("names per day", int((sig.notna().sum(axis=1)).loc[lo:hi].mean()), "| mean overnight bps", round(1e4 * float(cut(on).stack().mean()), 2), "mean intraday bps", round(1e4 * float(cut(day).stack().mean()), 2))
print("gross bps a day: O1", round(1e4 * cut(g_on).mean(), 2), "(long", round(1e4 * cut(lg).mean(), 2), "short", round(1e4 * cut(sh).mean(), 2), ") intraday leg", round(1e4 * cut(g_day).mean(), 2))
for r, g, m in (("O1", g_on, 1), ("O2", g_on + g_day, 2)):
    for nm, c in (("maker 2+2", 4e-4), ("gate 2+5.5", 7.5e-4), ("taker 5.5+5.5", 11e-4)):
        x = cut(g - m * c * act); y = x.groupby(x.index.year).sum() * 100; out[f"{r} {nm}"] = st(x) | dict(pos_years=round(float((y > 0).mean()), 2), years={int(k): round(v, 1) for k, v in y.items()}); print(r, nm, json.dumps(out[f"{r} {nm}"]))
rng = np.random.default_rng(1); q = []
for i in range(20): z = sig.where(sig.isna(), rng.random(sig.shape)); w = weights(z); q.append(1e4 * cut((w * on.fillna(0)).sum(axis=1)).mean())
print("control gross bps a day, p50 / p95:", np.round(np.percentile(q, [50, 95]), 2)); (Path(__file__).parent / f"overnight_{sys.argv[1]}.json").write_text(json.dumps(out, indent=1))
