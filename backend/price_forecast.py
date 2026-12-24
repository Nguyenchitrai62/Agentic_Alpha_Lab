"""Price ranges for the 5 majors, 1 / 3 / 7 days ahead, at every closed 4h bar (research/diagnostics/fcast/PLAN.md, row R1).

A HAR regression forecasts the volatility of the next h bars from the range-based volatility of the last 1 / 6 / 42 / 180 bars; the range is that volatility times
the quantiles that past standardised returns really had. Direction is deliberately absent: P(up) from the pipeline was not better than the base rate on 3 years.
Information only: nothing here places or changes an order. Forecasts are stored before their outcome exists (INSERT OR IGNORE) and scored later.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import db

SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
BAR, DAY = 4 * 3600_000, 86400_000
HORIZONS = {"1d": 6, "3d": 18, "7d": 42}
Q = [.05, .1, .25, .5, .75, .9, .95]
LOOK = [1, 6, 42, 180]
REFIT_MS = 91 * DAY
# measured once on data the choice did not use (result_final.json): share of outcomes inside the 80 % range, most recent year / 2026-09-24..11-23
TESTED = {"1d": [.804, .804], "3d": [.841, .789], "7d": [.849, .764]}


def features(d: pd.DataFrame) -> pd.DataFrame:
    """Log volatility per bar over the look-backs (Garman-Klass), using bars up to and including the row's own closed bar."""
    gk = (.5 * np.log(d.h / d.l) ** 2 - (2 * np.log(2) - 1) * np.log(d.c / d.o) ** 2).clip(lower=0)
    x = pd.DataFrame({f"v{n}": .5 * np.log(gk.rolling(n, min_periods=max(1, int(n * .8))).mean() + 1e-8) for n in LOOK})
    x["gk"] = gk
    return x


def fit(candles: dict, now_ms: int) -> dict:
    """Pooled over the coins; only rows whose target has ended before `now_ms` minus one day."""
    out = {"fitted_at": int(now_ms), "h": {}}
    for name, h in HORIZONS.items():
        X, rv, y = [], [], []
        for d in candles.values():
            f, c = features(d), np.log(d.c)
            r = np.log(np.sqrt(f.gk[::-1].rolling(h, min_periods=h).mean()[::-1].shift(-1)) + 1e-4)
            t = pd.concat([f[[f"v{n}" for n in LOOK]], r.rename("rv"), (c.shift(-h) - c).rename("y")], axis=1)
            t = t[t.index + (h + 1) * BAR <= now_ms - DAY].dropna()
            X.append(t.iloc[:, :4]); rv.append(t.rv); y.append(t.y)
        X, rv, y = (np.concatenate([np.asarray(a) for a in z]) for z in (X, rv, y))
        if len(y) < 5000:
            raise RuntimeError(f"price forecast: only {len(y)} training rows")
        mx = X.mean(0)
        Z = X - mx
        b = np.linalg.solve(Z.T @ Z + np.eye(4), Z.T @ (rv - rv.mean()))
        s = np.exp(rv.mean() + Z @ b) * np.sqrt(h)
        out["h"][name] = {"mx": mx.tolist(), "b": b.tolist(), "a": float(rv.mean()), "q": np.quantile(y / s, Q).tolist(), "n": len(y)}
    return out


def predict(d: pd.DataFrame, par: dict) -> dict:
    """Price quantiles per horizon from the newest closed bar of `d`."""
    x, px, out = features(d.tail(LOOK[-1])).iloc[-1][[f"v{n}" for n in LOOK]].to_numpy(float), float(d.c.iloc[-1]), {}
    if not np.isfinite(x).all():
        raise RuntimeError("price forecast: not enough candles")
    for name, h in HORIZONS.items():
        p = par["h"][name]
        s = np.exp(p["a"] + (x - np.array(p["mx"])) @ np.array(p["b"])) * np.sqrt(h)
        out[name] = [float(px * np.exp(s * q)) for q in p["q"]]
    return out


def load(limit: int | None = None) -> dict:
    out = {}
    for s in SYMS:
        r = db.rows("SELECT t, o, h, l, c FROM candles WHERE symbol = ? AND interval = '4h' ORDER BY t DESC LIMIT ?", (s, limit or 10 ** 9))
        d = pd.DataFrame(r).set_index("t").sort_index()
        if (np.diff(d.index[-LOOK[-1]:]) != BAR).any():
            raise RuntimeError(f"price forecast: hole in the last {LOOK[-1]} bars of {s}")
        out[s] = d
    return out


def job(now_ms: int | None = None) -> str:
    """Forecast from the newest closed bar and store it. Refits the parameters when they are older than 91 days."""
    now, par, note = now_ms or db.now_ms(), db.kv_get("price_range_params"), ""
    if not par or now - par["fitted_at"] > REFIT_MS:
        par = fit(load(), now)
        db.kv_set("price_range_params", par)
        note = " (refitted)"
    k = load(LOOK[-1] + 5)
    t = {int(d.index[-1]) for d in k.values()}
    if len(t) != 1 or now - (t0 := t.pop() + BAR) >= BAR:  # t0 = close of that bar = the moment the forecast speaks from
        raise RuntimeError("price forecast: candles are not up to date")
    if now < t0:
        raise RuntimeError("price forecast: the newest bar is still forming")
    recs = [(t0, s, h, now, float(d.c.iloc[-1]), json.dumps([round(v, 8) for v in q])) for s, d in k.items() for h, q in predict(d, par).items()]
    with db.write() as c:
        c.executemany("INSERT OR IGNORE INTO price_forecasts(t, symbol, horizon, made_at, px, q) VALUES(?,?,?,?,?,?)", recs)
    return f"price forecast: {len(recs)} ranges{note}"


def view() -> dict:
    """The newest stored forecast + how often the stored 80 % ranges contained the real price so far."""
    last = db.one("SELECT MAX(t) AS t FROM price_forecasts")["t"]
    out = {"t": last, "tested": TESTED, "live": {}, "rows": []}
    if last is None:
        return out
    for r in db.rows("SELECT symbol, horizon, made_at, px, q FROM price_forecasts WHERE t = ?", (last,)):
        q = json.loads(r["q"])
        out["rows"].append({"symbol": r["symbol"], "horizon": r["horizon"], "until": last + HORIZONS[r["horizon"]] * BAR, "px": r["px"],
                            "lo80": q[1], "lo50": q[2], "hi50": q[4], "hi80": q[5]})
    for name, h in HORIZONS.items():
        z = db.rows("SELECT f.q, k.c FROM price_forecasts f JOIN candles k ON k.symbol = f.symbol AND k.interval = '4h' AND k.t = f.t + ? WHERE f.horizon = ?",
                    ((h - 1) * BAR, name))
        inside = [json.loads(r["q"])[1] <= r["c"] <= json.loads(r["q"])[5] for r in z]
        out["live"][name] = {"n": len(z), "inside80": round(sum(inside) / len(z), 3) if z else None}
    return out
