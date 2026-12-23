"""Live extension of the 4h large-order flow aggregates (research output only - public market data, no orders).

The public archive (scripts/fetch_aggtrades_flow.py) lags about one day. This collector fills the gap from the Binance REST
endpoint /fapi/v1/aggTrades (fromId pagination, resumable): every run fetches the aggTrades since the last seen id and adds them to
the same UTC 4h x notional-tier buckets (taker buy / sell notional and count). State per symbol:
data/raw/aggflow_20260928/live_state_{SYM}.json (last id + buckets after the archive end). `combined_flow(sym)` returns the archive
rows plus the live buckets after the archive's last bar - only buckets whose 4h bar has closed are returned (a partial bar never
reaches the features).

  python scripts/aggflow_live.py            # update all majors (fill-level, v236 W2)
  python scripts/aggflow_live.py --orders   # order-level tiers (v240 O1: consecutive aggTrades with the same time and side = one
                                            # taker order; an order cut by a page boundary is carried over to the next page / run)
  python scripts/aggflow_live.py --both     # both stores from ONE download of every trade page (what the backend runs)
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

OUT = Path("data/raw/aggflow_20260928")
OUT_ORDERS = Path("data/raw/aggflow_20260928_orders")
SYMS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT")
TIERS = (0.0, 1e4, 1e5, 1e6, np.inf)
TNAME = ("lt10k", "10k_100k", "100k_1m", "ge1m")
COLS = [f"{a}_{b}" for a in ("buy", "sell", "n") for b in TNAME]
# per symbol per run (weight 20 each); a backlog continues on the next run. One 4h BTC bar alone needs ~260 calls on average
# (up to ~1400), so a small cap never catches up.
MAX_CALLS = int(os.environ.get("AGGFLOW_MAX_CALLS", "400"))
WEIGHT_PAUSE = int(os.environ.get("AGGFLOW_WEIGHT_PAUSE", "1200"))  # pause until the next minute when the IP's used weight (limit 2400/min) passes this, so the advisors never hit 429
# Earliest frozen paper decision: 2026-09-28; its member features use 120 days of recent rows
# plus 540 x 4h bars of flow warmup. Older research archive gaps must not block current paper runs.
FLOW_CHECK_START = pd.Timestamp("2026-03-01", tz="UTC")


def _base_url() -> str:
    from agentic_alpha_lab.data.binance_usdm import BASE_URL
    return BASE_URL


def _archive(sym: str, base: Path | None = None) -> pd.DataFrame:
    p = (base or OUT) / f"{sym}_flow_4h.parquet"
    return pd.read_parquet(p).sort_index() if p.exists() else pd.DataFrame(columns=COLS)


def _add(buckets, arch_end, t, n, sell):
    tier = pd.cut(n, TIERS, right=False, labels=TNAME)
    g = pd.DataFrame({"t": t, "tier": tier, "buy": n.where(~sell, 0.0), "sell": n.where(sell, 0.0), "n": 1.0})
    for (bt, tr), row in g.groupby(["t", "tier"], observed=True)[["buy", "sell", "n"]].sum().iterrows():
        if bt < arch_end:
            continue  # already in the archive
        b = buckets.setdefault(bt, {c: 0.0 for c in COLS})
        for k in ("buy", "sell", "n"):
            b[f"{k}_{tr}"] += float(row[k])


def _save_state(path: Path, state: dict) -> None:
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=path.stem, suffix=".tmp")
    temp = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def update(sym: str, session: requests.Session, orders: bool = False) -> str:
    base = OUT_ORDERS if orders else OUT
    sp = base / f"live_state_{sym}.json"
    arch = _archive(sym, base)
    if arch.empty:
        raise RuntimeError(f"{sym}: missing flow archive; run fetch_aggtrades_flow.py first")
    from agentic_alpha_lab.data.coverage import missing_ranges
    gaps = missing_ranges((t.value // 1_000_000 for t in arch.index),
                          FLOW_CHECK_START.value // 1_000_000,
                          arch.index.max().value // 1_000_000, 4 * 3600_000)
    if gaps:
        raise RuntimeError(f"{sym}: flow archive has missing bars; refresh its source files first")
    arch_end = arch.index.max() + pd.Timedelta(hours=4)
    try:
        st = json.loads(sp.read_text()) if sp.exists() else {}
    except ValueError:  # a legacy writer interrupted at shutdown: rebuild from the refreshed archive end
        st = {}
    # A refreshed archive can cover the old live cursor after long downtime. Resume REST from its new end.
    if st and pd.Timestamp(st.get("updated_at", "1970-01-01T00:00:00Z")) <= arch_end:
        st = {}
    url = f"{_base_url()}/fapi/v1/aggTrades"
    if not st.get("last_id"):
        start_ms = int(arch_end.timestamp() * 1000)
        j = session.get(url, params={"symbol": sym, "startTime": start_ms, "endTime": start_ms + 3_599_999, "limit": 1}, timeout=30).json()
        if isinstance(j, dict):  # e.g. -4166: the time search only reaches back 2 days -> refresh the archive first
            raise RuntimeError(f"{sym}: cannot locate the first live trade after {arch_end}: {j} (run fetch_aggtrades_flow.py first)")
        if not j:
            if arch_end < pd.Timestamp.now(tz="UTC").floor("4h"):
                raise RuntimeError(f"{sym}: live flow still missing after {arch_end}")
            return f"{sym}: no trades after {arch_end}"
        st = {"last_id": int(j[0]["a"]) - 1, "buckets": {}}
    buckets = {pd.Timestamp(k): v for k, v in st.get("buckets", {}).items()}
    calls, n_new, exhausted = 0, 0, False
    while calls < MAX_CALLS:
        r = session.get(url, params={"symbol": sym, "fromId": st["last_id"] + 1, "limit": 1000}, timeout=30)
        calls += 1
        if r.status_code == 429 or r.status_code == 418:
            time.sleep(60)
            continue
        r.raise_for_status()
        if int(r.headers.get("X-MBX-USED-WEIGHT-1M", 0) or 0) > WEIGHT_PAUSE:
            pause_s = int(61 - time.time() % 60)
            print(f"  {sym}: weight pause {pause_s}s (quota {WEIGHT_PAUSE}/2400 reached)...", flush=True)
            time.sleep(pause_s)
        j = r.json()
        if not j:
            exhausted = True
            break
        d = pd.DataFrame(j)
        n = d["p"].astype(float) * d["q"].astype(float)
        sell = d["m"].astype(bool)
        if orders:
            T = d["T"].astype("int64")
            pend = st.get("pending")
            if pend:  # an order cut by the previous page: prepend it
                T = pd.concat([pd.Series([int(pend["T"])]), T], ignore_index=True)
                n = pd.concat([pd.Series([float(pend["n"])]), n], ignore_index=True)
                sell = pd.concat([pd.Series([bool(pend["m"])]), sell], ignore_index=True)
            oid = ((T != T.shift()) | (sell != sell.shift())).cumsum()
            o = pd.DataFrame({"T": T, "m": sell, "n": n}).groupby(oid, sort=False).agg(T=("T", "first"), m=("m", "first"), n=("n", "sum"))
            st["pending"] = {"T": int(o["T"].iloc[-1]), "m": bool(o["m"].iloc[-1]), "n": float(o["n"].iloc[-1])}  # may continue
            o = o.iloc[:-1]
            _add(buckets, arch_end, pd.to_datetime(o["T"], unit="ms", utc=True).dt.floor("4h"), o["n"], o["m"].astype(bool))
        else:
            _add(buckets, arch_end, pd.to_datetime(d["T"], unit="ms", utc=True).dt.floor("4h"), n, sell)
        st["last_id"] = int(d["a"].iloc[-1])
        st["last_trade_ms"] = int(d["T"].iloc[-1])
        n_new += len(d)
        if calls % 50 == 0:
            b_kept = {k: v for k, v in buckets.items() if k >= arch_end}
            st["buckets"] = {str(k): v for k, v in sorted(b_kept.items())}
            st["updated_at"] = pd.Timestamp.now(tz="UTC").isoformat()
            st["closed_coverage_complete"] = False  # checkpoint only: the run may still be killed
            _save_state(sp, st)
            print(f"  {sym}: {calls}/{MAX_CALLS} calls (+{n_new} aggTrades, up to {pd.to_datetime(st['last_trade_ms'], unit='ms', utc=True)})...", flush=True)
        if len(d) < 1000:
            exhausted = True
            break
    # drop buckets the archive now covers
    buckets = {k: v for k, v in buckets.items() if k >= arch_end}
    st["buckets"] = {str(k): v for k, v in sorted(buckets.items())}
    st["updated_at"] = pd.Timestamp.now(tz="UTC").isoformat()
    closed_ms = int(pd.Timestamp.now(tz="UTC").floor("4h").timestamp() * 1000)
    live_gaps = missing_ranges((t.value // 1_000_000 for t in buckets),
                               arch_end.value // 1_000_000, closed_ms - 4 * 3600_000, 4 * 3600_000)
    complete = (exhausted or st.get("last_trade_ms", 0) >= closed_ms) and not live_gaps
    st["closed_coverage_complete"] = complete
    _save_state(sp, st)
    if not complete:
        raise RuntimeError(f"{sym}: live flow backlog remains after {calls} calls; cursor saved for retry")
    return f"{sym}: +{n_new} aggTrades in {calls} calls, live buckets {len(buckets)} from {min(buckets) if buckets else '-'}"


def combined_flow(sym: str, now: pd.Timestamp | None = None, orders: bool = False) -> pd.DataFrame:
    """Archive + closed live buckets after the archive end (same columns as the archive parquet)."""
    now = now or pd.Timestamp.now(tz="UTC")
    base = OUT_ORDERS if orders else OUT
    arch = _archive(sym, base)
    sp = base / f"live_state_{sym}.json"
    if not sp.exists():
        return arch
    st = json.loads(sp.read_text())
    live = pd.DataFrame.from_dict(st.get("buckets", {}), orient="index")
    if live.empty:
        return arch
    live.index = pd.to_datetime(live.index, utc=True)
    arch_end = (arch.index.max() + pd.Timedelta(hours=4)) if len(arch) else live.index.min()
    live = live[(live.index >= arch_end) & (live.index + pd.Timedelta(hours=4) <= now)]
    return pd.concat([arch, live[arch.columns.intersection(live.columns)]]).sort_index()


class PageCache:
    """requests.Session look-alike that keeps every FULL aggTrades page (1000 consecutive ids never change), so the fill-level and the
    order-level pass over the same ids cost one download instead of two (Binance weight is what limits a catch-up)."""

    def __init__(self, session):
        self.session, self.pages, self.hits = session, {}, 0

    def get(self, url, params=None, **kw):
        key = (params.get("symbol"), params["fromId"]) if params and "fromId" in params else None
        if key in self.pages:
            self.hits += 1
            r = requests.Response()
            r.status_code, r._content = 200, self.pages.pop(key)  # each page is read once more, then freed
            return r
        r = self.session.get(url, params=params, **kw)
        if key and r.status_code == 200 and len(r.json()) == 1000:
            self.pages[key] = r.content
        return r


def update_both(sym: str, session, rounds: int = 8) -> list[str]:
    """Fill- and order-level stores of one symbol; a backlog longer than MAX_CALLS continues here, saved after every round."""
    out = []
    for i in range(rounds):
        cache, out, backlog = PageCache(session), [], False
        for orders in (False, True):
            try:
                out.append(("orders " if orders else "") + update(sym, cache, orders))
            except RuntimeError as e:
                if "backlog remains" not in str(e):
                    raise
                backlog = True
                out.append(f"{'orders ' if orders else ''}{e}")
        if not backlog:
            return out
        print(f"  {sym}: catch-up round {i + 1}/{rounds} saved", flush=True)
    raise RuntimeError(" | ".join(out))


def main():
    import sys
    if "--both" in sys.argv:
        s, errs = requests.Session(), []
        for sym in SYMS:
            try:
                print(" | ".join(update_both(sym, s)), flush=True)
            except Exception as e:  # noqa: BLE001 - the other symbols still advance; the exit code reports the failure
                errs.append(f"{sym} update failed: {e}")
                print(errs[-1], file=sys.stderr, flush=True)
        sys.exit(1 if errs else 0)
    orders = "--orders" in sys.argv
    s = requests.Session()
    prefix = "orders " if orders else ""
    errs = []
    for sym in SYMS:
        try:
            print(prefix + update(sym, s, orders), flush=True)
        except Exception as e:
            msg = f"{prefix}{sym} update failed: {e}"
            print(msg, file=sys.stderr, flush=True)
            errs.append(msg)
    if errs:
        sys.exit(1)


if __name__ == "__main__":
    main()
