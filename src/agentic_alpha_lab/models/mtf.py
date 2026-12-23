"""Multi-timeframe MA-ribbon features and a walk-forward model for intraday decisions (ma-sr program).

Features for each decision bar come from its own timeframe and from higher
timeframes joined as of the decision bar close (only closed higher-TF bars).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from agentic_alpha_lab.backtest.bracket import atr

PERIODS = (20, 50, 100, 200)


def ribbon_block(bars: pd.DataFrame, prefix: str) -> pd.DataFrame:
    """MA-ribbon parameters of one timeframe: distances in ATR, slopes, order score, touches."""
    c = bars["close"]
    a = pd.Series(atr(bars), index=bars.index)
    out = pd.DataFrame(index=bars.index)
    order = []
    for kind in ("sma", "ema"):
        mas = {}
        for p in PERIODS:
            ma = c.rolling(p, min_periods=p).mean() if kind == "sma" else c.ewm(span=p, adjust=False, min_periods=p).mean()
            mas[p] = ma
            out[f"{prefix}_{kind}{p}_dist"] = (c - ma) / a
            out[f"{prefix}_{kind}{p}_slope"] = (ma - ma.shift(5)) / a
            prev = ma.shift(1)  # level known before the bar
            touch = (bars["low"] <= prev) & (bars["high"] >= prev)
            out[f"{prefix}_{kind}{p}_touch20"] = touch.astype(float).rolling(20).sum()
        if kind == "sma":
            s = sum(np.sign(mas[PERIODS[i]] - mas[PERIODS[i + 1]]) for i in range(len(PERIODS) - 1))
            order.append(s + np.sign(c - mas[20]))
    out[f"{prefix}_ribbon_order"] = order[0]
    dists = out[[f"{prefix}_sma{p}_dist" for p in PERIODS] + [f"{prefix}_ema{p}_dist" for p in PERIODS]]
    above = dists.where(dists < 0)  # MA above price -> negative distance
    below = dists.where(dists > 0)
    out[f"{prefix}_nearest_res"] = -above.max(axis=1)  # ATR to nearest MA above
    out[f"{prefix}_nearest_sup"] = below.min(axis=1)  # ATR to nearest MA below
    out[f"{prefix}_confluence"] = (dists.abs() < 0.5).sum(axis=1).astype(float)
    out[f"{prefix}_atr_pct"] = a / c
    lc = np.log(c)
    for k in (1, 4, 12, 24):
        out[f"{prefix}_ret{k}"] = lc.diff(k)
    return out


def asof(bars: pd.DataFrame, higher: pd.DataFrame, feats: pd.DataFrame) -> pd.DataFrame:
    left = pd.DataFrame({"t": bars["close_time"].to_numpy()})
    right = feats.copy()
    right["t"] = higher["close_time"].to_numpy()
    m = pd.merge_asof(left, right.sort_values("t"), on="t", direction="backward")
    m.index = bars.index
    return m.drop(columns=["t"])


def mtf_matrix(bars: pd.DataFrame, higher: dict[str, pd.DataFrame], tf: str) -> pd.DataFrame:
    parts = [ribbon_block(bars, tf)]
    for name, hb in higher.items():
        parts.append(asof(bars, hb, ribbon_block(hb, name)))
    x = pd.concat(parts, axis=1).replace([np.inf, -np.inf], np.nan)
    x[f"{tf}_hour"] = bars["open_time"].dt.hour.astype(float)
    return x
