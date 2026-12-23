"""Walk-forward triple-barrier classifier pipeline (protocol pattern_lab_r1).

Decision bars (4h or 1d) get base features, optional pattern/indicator
feature blocks, and daily context joined as of the decision bar close.
"""

from __future__ import annotations

import importlib
from typing import Callable

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from agentic_alpha_lab.backtest.bracket import atr

FEATURE_MODULES = {
    "cdl": "agentic_alpha_lab.patterns.candles",
    "chp": "agentic_alpha_lab.patterns.chart",
    "ind": "agentic_alpha_lab.patterns.indicators",
    "sea": "agentic_alpha_lab.patterns.seasonality",
    "pos": "agentic_alpha_lab.patterns.positioning",
    "brd": "agentic_alpha_lab.patterns.breadth",
    "mac": "agentic_alpha_lab.patterns.macro",
    "dvol": "agentic_alpha_lab.patterns.implied_vol",
}


def base_features(bars: pd.DataFrame) -> pd.DataFrame:
    c = bars["close"]
    logc = np.log(c)
    out = pd.DataFrame(index=bars.index)
    for k in (1, 3, 6, 12, 24, 42, 84):
        out[f"base_ret{k}"] = logc.diff(k)
    r1 = logc.diff()
    out["base_vol12"] = r1.rolling(12).std()
    out["base_vol42"] = r1.rolling(42).std()
    out["base_vol_ratio"] = out["base_vol12"] / out["base_vol42"]
    out["base_atr_pct"] = atr(bars) / c
    for k in (20, 50, 200):
        out[f"base_dist_sma{k}"] = np.log(c / c.rolling(k, min_periods=k).mean())
    lv = np.log(bars["quote_volume"])
    out["base_volume_z"] = (lv - lv.rolling(42).mean()) / lv.rolling(42).std()
    out["base_taker_ratio"] = bars["taker_buy_volume"].rolling(6).sum() / bars["volume"].rolling(6).sum()
    out["base_hour"] = bars["open_time"].dt.hour.astype(float)
    out["base_dow"] = bars["open_time"].dt.dayofweek.astype(float)
    return out


def daily_context(daily: pd.DataFrame) -> pd.DataFrame:
    c = daily["close"]
    s50, s200 = c.rolling(50, min_periods=50).mean(), c.rolling(200, min_periods=200).mean()
    out = pd.DataFrame(index=daily.index)
    out["d_dist_sma50"] = np.log(c / s50)
    out["d_dist_sma200"] = np.log(c / s200)
    out["d_sma50_200"] = np.log(s50 / s200)
    ribbon = np.where((c > s50) & (s50 > s200), 1.0, np.where((c < s50) & (s50 < s200), -1.0, 0.0))
    out["d_ribbon"] = np.where(s200.notna(), ribbon, np.nan)
    out["d_ret7"] = np.log(c).diff(7)
    out["d_ret30"] = np.log(c).diff(30)
    out["d_vol30"] = np.log(c).diff().rolling(30).std()
    return out


def join_daily(bars: pd.DataFrame, daily: pd.DataFrame, daily_feats: pd.DataFrame) -> pd.DataFrame:
    """As-of join: each decision bar sees the last daily bar closed at or before its own close."""
    left = pd.DataFrame({"close_time": bars["close_time"].to_numpy()})
    right = daily_feats.copy()
    right["close_time"] = daily["close_time"].to_numpy()
    merged = pd.merge_asof(left, right.sort_values("close_time"), on="close_time", direction="backward")
    merged.index = bars.index
    return merged.drop(columns=["close_time"])


def funding_features(bars: pd.DataFrame, funding: pd.DataFrame) -> pd.DataFrame:
    ft = funding["fundingTime"].to_numpy()
    cum = np.concatenate([[0.0], np.cumsum(funding["fundingRate"].to_numpy())])
    n_known = np.searchsorted(ft, bars["close_time"].to_numpy(), side="right")
    out = pd.DataFrame(index=bars.index)
    for k, name in ((3, "fund_1d"), (21, "fund_7d"), (90, "fund_30d")):
        lo = np.maximum(n_known - k, 0)
        cnt = n_known - lo
        out[name] = np.where(cnt > 0, (cum[n_known] - cum[lo]) / np.maximum(cnt, 1), np.nan)
    return out


def module_features(block: str, bars: pd.DataFrame) -> pd.DataFrame:
    mod = importlib.import_module(FEATURE_MODULES[block])
    feats = mod.compute(bars).astype(float)
    ev = mod.events(bars).astype(float)
    ev.columns = [f"{c}__ev" for c in ev.columns]
    return pd.concat([feats, ev], axis=1)


def build_matrix(bars: pd.DataFrame, daily: pd.DataFrame, funding: pd.DataFrame, blocks: tuple[str, ...], daily_blocks: bool = True) -> pd.DataFrame:
    parts = [base_features(bars), funding_features(bars, funding), join_daily(bars, daily, daily_context(daily))]
    for b in blocks:
        parts.append(module_features(b, bars))
        if daily_blocks and not bars["close_time"].equals(daily["close_time"]):
            d = module_features(b, daily)
            d.columns = [f"d_{c}" for c in d.columns]
            parts.append(join_daily(bars, daily, d))
    x = pd.concat(parts, axis=1)
    x = x.replace([np.inf, -np.inf], np.nan)
    # drop constant or all-missing columns (decided on the matrix passed in, which is development-only when fitting)
    return x


def make_model() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_depth=4, learning_rate=0.03, max_iter=400, min_samples_leaf=100, l2_regularization=1.0, random_state=0
    )


def walk_forward_probs(
    x: pd.DataFrame,
    y_long: np.ndarray,
    y_short: np.ndarray,
    realized_at: np.ndarray,
    first: int,
    last: int,
    refit_every: int,
    embargo: int,
    fit_limit: int | None = None,
) -> np.ndarray:
    """(2, n) probabilities for decisions first..last. ``fit_limit`` freezes training at that index."""
    p = np.full((2, len(x)), np.nan)
    xv = x.to_numpy(np.float32)
    for r in range(first, last + 1, refit_every):
        cutoff = r if fit_limit is None else min(r, fit_limit)
        idx = np.arange(r, min(r + refit_every, last + 1))
        for row, y in ((0, y_long), (1, y_short)):
            m = (realized_at + embargo < cutoff) & ~np.isnan(y)
            model = make_model()
            model.fit(xv[m], y[m].astype(int))
            p[row, idx] = model.predict_proba(xv[idx])[:, 1]
    return p


def policy(p: np.ndarray, threshold: float, gate: np.ndarray | None = None) -> np.ndarray:
    pl, ps = np.nan_to_num(p[0], nan=0.0), np.nan_to_num(p[1], nan=0.0)
    sig = np.where((pl >= ps) & (pl > threshold), 1, np.where((ps > pl) & (ps > threshold), -1, 0))
    if gate is not None:
        g = np.nan_to_num(gate, nan=0.0)
        sig = np.where((sig == 1) & (g != 1), 0, sig)
        sig = np.where((sig == -1) & (g != -1), 0, sig)
    return sig.astype(int)
