"""Daily MA-ribbon feature set and walk-forward classifier (protocol ma_ribbon_r1)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HORIZON = 10
EMBARGO = 10


def daily_features(bars: pd.DataFrame, funding: pd.DataFrame) -> pd.DataFrame:
    """Features at the close of each daily bar, using only data up to that close."""
    c = bars["close"]
    logc = np.log(c)
    out = pd.DataFrame(index=bars.index)
    sma = {k: c.rolling(k, min_periods=k).mean() for k in (20, 50, 100, 200)}
    for k, s in sma.items():
        out[f"dist_sma{k}"] = np.log(c / s)
    out["sma50_200"] = np.log(sma[50] / sma[200])
    out["sma50_slope10"] = np.log(sma[50] / sma[50].shift(10))
    out["sma200_slope20"] = np.log(sma[200] / sma[200].shift(20))
    for k in (1, 3, 7, 14, 30, 60, 90):
        out[f"ret{k}"] = logc.diff(k)
    r1 = logc.diff()
    out["vol14"] = r1.rolling(14).std()
    out["vol30"] = r1.rolling(30).std()
    out["vol_ratio"] = out["vol14"] / out["vol30"]
    lo, hi = bars["low"].rolling(60).min(), bars["high"].rolling(60).max()
    out["range_pos60"] = (c - lo) / (hi - lo)
    # funding known at or before the bar close
    close_times = bars["close_time"].to_numpy()
    ft = funding["fundingTime"].to_numpy()
    cum = np.concatenate([[0.0], np.cumsum(funding["fundingRate"].to_numpy())])
    n_known = np.searchsorted(ft, close_times, side="right")
    for days, name in ((7, "funding7"), (30, "funding30")):
        k = days * 3
        lo_i = np.maximum(n_known - k, 0)
        cnt = n_known - lo_i
        out[name] = np.where(cnt > 0, (cum[n_known] - cum[lo_i]) / np.maximum(cnt, 1), np.nan)
    lv = np.log(bars["quote_volume"])
    out["volume_z30"] = (lv - lv.rolling(30).mean()) / lv.rolling(30).std()
    out["taker_ratio7"] = bars["taker_buy_volume"].rolling(7).sum() / bars["volume"].rolling(7).sum()
    out["sma50_gt_200"] = (sma[50] > sma[200]).astype(float).where(sma[200].notna())
    return out


def labels(bars: pd.DataFrame) -> pd.Series:
    """1 if open[t+1+H] > open[t+1]; NaN when not yet realized. Realized at bar t+1+H."""
    o = bars["open"]
    fwd = np.log(o.shift(-(1 + HORIZON)) / o.shift(-1))
    return (fwd > 0).astype(float).where(fwd.notna())


FEATURES = [
    "dist_sma20", "dist_sma50", "dist_sma100", "dist_sma200", "sma50_200", "sma50_slope10",
    "sma200_slope20", "ret1", "ret3", "ret7", "ret14", "ret30", "ret60", "ret90", "vol14", "vol30",
    "vol_ratio", "range_pos60", "funding7", "funding30", "volume_z30", "taker_ratio7",
]


def make_model(name: str):
    if name == "HGB":
        return HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.03, max_iter=300, min_samples_leaf=40, l2_regularization=1.0, random_state=0
        )
    if name == "LR":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))
    raise ValueError(name)


def trainable_mask(feats: pd.DataFrame, y: pd.Series, fit_index: int) -> np.ndarray:
    """Rows whose label was realized at least EMBARGO bars before ``fit_index``."""
    idx = np.arange(len(feats))
    realized_at = idx + 1 + HORIZON
    ok = (realized_at <= fit_index - EMBARGO) & y.notna().to_numpy()
    ok &= feats[FEATURES].notna().all(axis=1).to_numpy()
    return ok


def fit_predict(feats: pd.DataFrame, y: pd.Series, model: str, fit_index: int, pred_idx: np.ndarray) -> np.ndarray:
    mask = trainable_mask(feats, y, fit_index)
    m = make_model(model)
    m.fit(feats.loc[mask, FEATURES].to_numpy(), y[mask].to_numpy().astype(int))
    x = feats.iloc[pred_idx][FEATURES]
    p = np.full(len(pred_idx), np.nan)
    good = x.notna().all(axis=1).to_numpy()
    if good.any():
        p[good] = m.predict_proba(x[good].to_numpy())[:, 1]
    return p


def walk_forward(
    feats: pd.DataFrame, y: pd.Series, model: str, first: int, last: int, refit_every: int = 90
) -> np.ndarray:
    """Probabilities for decision bars ``first..last``, refitting every ``refit_every`` bars."""
    p = np.full(len(feats), np.nan)
    for r in range(first, last + 1, refit_every):
        idx = np.arange(r, min(r + refit_every, last + 1))
        p[idx] = fit_predict(feats, y, model, r, idx)
    return p


def ml_target(p: np.ndarray, gate: np.ndarray | None, long_th: float = 0.55, short_th: float = 0.45) -> np.ndarray:
    t = np.zeros(len(p), dtype=int)
    with np.errstate(invalid="ignore"):
        t[p > long_th] = 1
        t[p < short_th] = -1
    if gate is not None:
        t[(t == 1) & ~(gate == 1)] = 0
        t[(t == -1) & ~(gate == 0)] = 0
    t[np.isnan(p)] = 0
    return t
