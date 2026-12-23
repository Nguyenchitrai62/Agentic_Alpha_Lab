"""asof_cache: cached slices equal direct requests, funding never passes the as-of time, one download per series, undo works."""
import importlib.util
import types
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("asof_cache", ROOT / "scripts/asof_cache.py")
ac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac)


def test_cached_slices_equal_direct_requests(monkeypatch):
    import agentic_alpha_lab.data.binance_usdm as bu
    calls = []

    def raw(symbol, interval, start, end=None, session=None):
        calls.append(symbol)
        lo, hi = (pd.Timestamp(bu._to_utc_ms(x), unit="ms", tz="UTC") for x in (start, end))
        g = pd.date_range("2023-01-01", "2027-01-01", freq=interval, tz="UTC")
        g = g[(g >= lo) & (g <= hi)]
        return pd.DataFrame({"open_time": g, "close": range(len(g))}).assign(close=lambda d: d.open_time.astype("int64"))

    fund = [{"symbol": "X", "fundingRate": "0.0001", "fundingTime": int(t.value // 10**6)}
            for t in pd.date_range("2023-01-01", "2027-01-01", freq="8h", tz="UTC")]

    class Resp:
        def __init__(self, rows): self.rows = rows
        def raise_for_status(self): pass
        def json(self): return self.rows

    class Session:
        def get(self, url, params, timeout): return Resp([f for f in fund if f["fundingTime"] <= params["endTime"]][-params["limit"]:])

    monkeypatch.setattr(bu, "fetch_klines", raw)
    member = types.ModuleType("member")
    member.funding_asof = original = lambda s, sym: None
    first, last = pd.Timestamp("2026-10-15 15:59:59.999", tz="UTC"), pd.Timestamp("2026-12-23 03:59:59.999", tz="UTC")
    undo = ac.install(member, first, last)
    for t in (first, pd.Timestamp("2026-11-20 07:59:59.999", tz="UTC"), last):
        monkeypatch.setenv("ADVISOR_ASOF", str(t))
        for iv, days in (("4h", 500), ("1d", 800)):
            args = ("X", iv, (t - pd.Timedelta(days=days)).to_pydatetime(), t.to_pydatetime())
            pd.testing.assert_frame_equal(bu.fetch_klines(*args), raw(*args))
        f = member.funding_asof(Session(), "X")
        assert len(f) == 1000 and f.fundingTime.max() <= t and t - f.fundingTime.max() < pd.Timedelta(hours=8)
    assert len(calls) == 2 + 6  # two cached downloads + the six direct reference calls above
    undo()
    assert bu.fetch_klines is raw and member.funding_asof is original
