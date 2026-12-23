"""One download of closed klines / funding for a run of as-of advisor calls (catch-up after downtime).

Every as-of advise() downloads 500 days of 4h and 800 days of 1d klines plus the funding history of five symbols (~18 s), so filling
400 missed bars took hours. Closed klines and settled funding never change: load each series once and serve exactly the slice the
advisor asks for. Checked on 2026-12-24 against every row logged live 2026-09-29 .. 2026-10-15: identical up to the 4-decimal rounding.
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
LOOKBACK_DAYS = {"4h": 520, "1d": 830}  # advisors ask for 500 / 800 days before the as-of bar


def install(member, first: pd.Timestamp, last: pd.Timestamp):
    """Patch the loaders the member (and every advisor module it loaded) uses, for as-of bars first..last. Returns an undo function."""
    import agentic_alpha_lab.data.binance_usdm as bu
    raw, klines_by, funding_by = bu.fetch_klines, {}, {}
    ts = lambda x: pd.Timestamp(bu._to_utc_ms(x), unit="ms", tz="UTC")

    def klines(symbol, interval, start, end=None, session=None):
        if interval not in LOOKBACK_DAYS or end is None or ts(end) > last or ts(start) < first - pd.Timedelta(days=LOOKBACK_DAYS[interval]):
            return raw(symbol, interval, start, end, session=session)  # outside the cached span: ask the exchange
        k = (symbol, interval)
        if k not in klines_by:
            klines_by[k] = raw(symbol, interval, (first - pd.Timedelta(days=LOOKBACK_DAYS[interval])).to_pydatetime(), last.to_pydatetime(),
                               session=session)
        d = klines_by[k]
        return d[(d["open_time"] >= ts(start)) & (d["open_time"] <= ts(end))].reset_index(drop=True)

    def funding(session, sym):
        t = pd.Timestamp(os.environ["ADVISOR_ASOF"])
        if sym not in funding_by:
            rows, end = [], int(last.value // 1_000_000)
            while True:  # 1000 settlements before the first as-of bar are needed
                r = (session or requests).get(f"{bu.BASE_URL}/fapi/v1/fundingRate", params={"symbol": sym, "limit": 1000, "endTime": end}, timeout=60)
                r.raise_for_status()
                j = r.json()
                rows = j + rows
                if len(j) < 1000 or sum(x["fundingTime"] <= first.value // 1_000_000 for x in rows) >= 1000:
                    break
                end = j[0]["fundingTime"] - 1
            f = pd.DataFrame(rows).drop_duplicates("fundingTime").sort_values("fundingTime")
            f["fundingRate"] = f["fundingRate"].astype(float)
            f["fundingTime"] = pd.to_datetime(f["fundingTime"], unit="ms", utc=True)
            funding_by[sym] = f.reset_index(drop=True)
        f = funding_by[sym]
        return f[f["fundingTime"] <= t].tail(1000).reset_index(drop=True)

    undo, seen, todo = [(bu, "fetch_klines", raw)], set(), [member]
    bu.fetch_klines = klines
    while todo:
        m = todo.pop()
        if id(m) in seen:
            continue
        seen.add(id(m))
        if hasattr(m, "funding_asof"):
            undo.append((m, "funding_asof", m.funding_asof))
            m.funding_asof = funding
        if getattr(m, "fetch_klines", None) is raw:
            undo.append((m, "fetch_klines", raw))
            m.fetch_klines = klines
        for v in list(vars(m).values()):
            f = str(getattr(v, "__file__", "") or "")
            if type(v).__name__ == "module" and f and ROOT in Path(f).resolve().parents and ".venv" not in f:
                todo.append(v)

    def restore():
        for obj, name, value in reversed(undo):
            setattr(obj, name, value)
    return restore
