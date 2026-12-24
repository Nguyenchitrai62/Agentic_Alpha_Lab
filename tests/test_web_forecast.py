"""Price ranges: parity with the research code, no look-ahead, immutable log, scoring, endpoint. Temporary DB, no network."""
import importlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
BAR = 4 * 3600_000
T0 = 1_700_006_400_000 // BAR * BAR


@pytest.fixture()
def pf(tmp_path, monkeypatch):
    monkeypatch.setenv("WEB_DB_PATH", str(tmp_path / "app.db"))
    monkeypatch.setenv("WEB_SCHEDULER_ENABLED", "false")
    monkeypatch.setenv("AUTH_SESSION_SECRET", "test-secret")
    for m in [m for m in sys.modules if m == "backend" or m.startswith("backend.")]:
        del sys.modules[m]
    mod = importlib.import_module("backend.price_forecast")
    mod.db.init()
    return mod


def candles(n=1500, seed=0):
    r, out = np.random.default_rng(seed), {}
    for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"):
        v = .01 * np.exp(np.cumsum(r.normal(0, .05, n)) * .3)
        c = 100 * np.exp(np.cumsum(r.normal(0, 1, n) * v))
        o = np.r_[100, c[:-1]]
        out[s] = pd.DataFrame({"o": o, "h": np.maximum(o, c) * (1 + v / 2), "l": np.minimum(o, c) * (1 - v / 2), "c": c}, index=T0 + BAR * np.arange(n, dtype="int64"))
    return out


def store(pf, k):
    with pf.db.write() as c:
        for s, d in k.items():
            c.executemany("INSERT OR REPLACE INTO candles(symbol, interval, t, o, h, l, c, v) VALUES(?,'4h',?,?,?,?,?,1)", [(s, int(t), *map(float, r)) for t, r in zip(d.index, d.to_numpy())])


def test_same_numbers_as_the_research_code(pf):
    spec = importlib.util.spec_from_file_location("fcast_research", ROOT / "research/diagnostics/fcast/fcast.py")
    fc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fc)
    k = candles()
    names = {"o": "open", "h": "high", "l": "low", "c": "close"}
    K = {s: d.rename(columns=names).set_axis(pd.to_datetime(d.index, unit="ms", utc=True)) for s, d in k.items()}
    D = fc.table(K, pd.DataFrame())
    now = int(k["BTCUSDT"].index[-1]) + BAR
    par = pf.fit(k, now)
    for name, h in pf.HORIZONS.items():
        tr = D.dropna(subset=fc.VF + [f"y{h}", f"rv{h}"])
        tr = tr[tr.t + (h + 1) * fc.BAR <= pd.Timestamp(now, unit="ms", tz="UTC") - pd.Timedelta(days=1)]
        p = fc.fit_range(tr, h, "R1")
        assert len(tr) == par["h"][name]["n"]
        np.testing.assert_allclose(par["h"][name]["b"], p["b"], rtol=1e-6)
        np.testing.assert_allclose(par["h"][name]["q"], p["q"], rtol=1e-6)
        te = D[(D.sym == "SOLUSDT") & (D.t == D.t.max())]
        want = k["SOLUSDT"].c.iloc[-1] * np.exp(float(np.asarray(fc.scale(te, h, "R1", p))[0]) * np.array(p["q"]))
        np.testing.assert_allclose(pf.predict(k["SOLUSDT"], par)[name], want, rtol=1e-6)


def test_fit_and_forecast_ignore_later_candles(pf):
    k = candles()
    cut = int(k["BTCUSDT"].index[1300])
    past = {s: d[d.index < cut] for s, d in k.items()}
    a, b = pf.fit(k, cut), pf.fit(past, cut)
    assert a == b


def test_job_logs_once_scores_later_and_refuses_stale_candles(pf):
    k = candles()
    store(pf, {s: d.iloc[:1400] for s, d in k.items()})
    close = int(k["BTCUSDT"].index[1399]) + BAR
    with pytest.raises(RuntimeError, match="not up to date"):
        pf.job(close + BAR)
    assert pf.view()["rows"] == [] and pf.db.kv_get("price_range_params")["fitted_at"] == close + BAR  # fitted, nothing stored
    assert "15 ranges" in pf.job(close + 60_000)
    first = pf.db.rows("SELECT * FROM price_forecasts ORDER BY symbol, horizon")
    v = pf.view()
    assert v["t"] == close and len(v["rows"]) == 15 and v["live"]["1d"] == {"n": 0, "inside80": None}
    assert all(r["lo80"] < r["lo50"] < r["hi50"] < r["hi80"] for r in v["rows"])
    pf.db.kv_set("price_range_params", {**pf.db.kv_get("price_range_params"), "h": {h: {**p, "a": p["a"] + 1} for h, p in pf.db.kv_get("price_range_params")["h"].items()}})
    pf.job(close + 120_000)  # a second run of the same bar must not rewrite history
    assert pf.db.rows("SELECT * FROM price_forecasts ORDER BY symbol, horizon") == first
    store(pf, {s: d.iloc[:1406] for s, d in k.items()})  # exactly one day later
    hits = [json.loads(r["q"])[1] <= k[r["symbol"]].c.iloc[1405] <= json.loads(r["q"])[5] for r in first if r["horizon"] == "1d"]
    live = pf.view()["live"]
    assert live["1d"] == {"n": 5, "inside80": sum(hits) / 5} and live["3d"]["n"] == 0


def test_hole_in_the_candles_is_refused(pf):
    k = candles()
    store(pf, {s: d.drop(d.index[1450]) for s, d in k.items()})
    with pytest.raises(RuntimeError, match="hole"):
        pf.job(int(k["BTCUSDT"].index[-1]) + BAR + 1)


def test_endpoint_needs_a_login(pf):
    from fastapi.testclient import TestClient
    server = importlib.import_module("backend.server")
    assert TestClient(server.app, base_url="https://testserver").get("/api/forecast").status_code == 401
    assert pf.view()["rows"] == []
