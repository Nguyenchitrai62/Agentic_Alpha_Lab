"""W1 of PLAN.md: US stock / ETF perps, fade the weekend move relative to the cross-section. weekend.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
D = Path(__file__).resolve().parents[3] / "data/raw/newsources_20261224"; k = pd.read_parquet(D / "tradfi_1h.parquet"); L = pd.read_parquet(D / "tradfi_list.parquet"); us = set(L[L.type == "EQUITY"].s); k = k[k.s.isin(us)].drop_duplicates(["s", "t"])
O = k.pivot(index="t", columns="s", values="open"); Q = k.pivot(index="t", columns="s", values="qv").fillna(0); H = pd.Timedelta(hours=1); f = pd.read_parquet(D / "tradfi_funding.parquet"); rows = []
for m in pd.date_range("2026-01-05", "2026-12-21", freq="7D", tz="UTC"):
    a, b, c = m - pd.Timedelta(hours=51), m, m + 15 * H                                       # Friday 21:00, Monday 00:00, Monday 15:00
    if not {a, b, c} <= set(O.index): continue
    v = Q.loc[a - pd.Timedelta(days=5):a - H].sum(); u = v[v > 5e6].index; s = (O.loc[b, u] / O.loc[a, u] - 1).dropna(); y = (O.loc[c, s.index] / O.loc[b, s.index] - 1).dropna(); s = s[y.index]
    if len(s) < 8: continue
    x = (s.rank() - (len(s) + 1) / 2); w = -x / x.abs().sum(); q = f[(f.t > b) & (f.t <= c) & f.symbol.isin(s.index)].groupby("symbol").fundingRate.sum().reindex(s.index).fillna(0)
    rows.append((m, len(s), 1e4 * float((w * y).sum()), 1e4 * float(-(w * q).sum()), float(s.corr(y, method="spearman")), 100 * float(s.std()), 100 * float(y.std())))
z = pd.DataFrame(rows, columns=["monday", "n", "gross_bp", "funding_bp", "ic", "wk_sd", "mon_sd"]); z["net_bp"] = z.gross_bp + z.funding_bp - 11; n = len(z) // 2; print("weekends", len(z), "first", z.monday.min().date(), "selection", n); z = z.iloc[:n] if sys.argv[1] == "sel" else z.iloc[n:]
t = lambda x: round(float(x.mean() / x.std() * len(x) ** .5), 2); print(z.round(2).to_string()); print(json.dumps(dict(gross_bp=round(z.gross_bp.mean(), 1), net_bp=round(z.net_bp.mean(), 1), t_gross=t(z.gross_bp), t_net=t(z.net_bp), sharpe_net=round(float(z.net_bp.mean() / z.net_bp.std() * 52 ** .5), 2), positive=round(float((z.net_bp > 0).mean()), 2), ic=round(z.ic.mean(), 3), mo_net_pct=round(z.net_bp.mean() * 4.35 / 100, 2))))
