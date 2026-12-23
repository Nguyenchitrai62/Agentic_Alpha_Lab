"""The bot dies with resting entries (PC off 2026-10-12 .. 12-24): exchange-side stops, order paging, stop limit, gap replay."""
import json

import pandas as pd
import pytest

from bot import mirror, run
from bot.bybit_v5 import Bybit
from bot.paper import PaperExchange

T0 = int(pd.Timestamp("2026-10-01T00:00:00Z").timestamp() * 1000)
MIN = 60_000
INST = {"BTCUSDT": dict(qty_step="0.001", min_qty="0.001", min_notional="5", tick="0.1")}


class Public:
    """Bybit kline semantics: a range longer than `limit` returns the NEWEST rows."""

    def __init__(self, price):
        self.price, self.calls = price, 0

    def public(self, path, start, end, limit, **kw):
        self.calls += 1
        rows = [[str(t), *[str(x) for x in self.price((t - T0) // MIN)]] for t in range(start, end + 1, MIN)]
        return dict(list=rows[-limit:][::-1])


def paper(tmp_path, price):
    ex = PaperExchange(Public(price), tmp_path / "exchange.json", 5000.0, ["BTCUSDT"])
    ex.cache_dir = tmp_path / "cache"
    ex.s["last_ms"] = {"BTCUSDT": T0}
    return ex


def falling(m):  # 100000 -> 70000 over 3000 minutes, then flat
    p = 100_000 - 10 * min(m, 3000)
    return p, p + 1, p - 11, p - 10


def test_gap_longer_than_one_page_is_replayed_minute_by_minute(tmp_path):
    ex = paper(tmp_path, falling)
    ex.s["orders"]["e"] = dict(symbol="BTCUSDT", side="Buy", orderType="Limit", qty="0.01", price="95000", positionIdx=1, t_ms=T0 - 1)
    ex.step(pd.Timestamp(T0 + 5000 * MIN, unit="ms", tz="UTC"))
    fill = ex.s["execs"][0]
    assert float(fill["execPrice"]) == 95_000 and abs((int(fill["execTime"]) - T0) // MIN - 499) <= 1  # when it happened, not on return
    assert ex.s["last_ms"]["BTCUSDT"] == T0 + 5000 * MIN
    assert ex.equity_usdt() == pytest.approx(5000 + 0.01 * (69_990 - 95_000), abs=2)


def test_attached_position_stop_limits_the_loss_without_a_bot(tmp_path):
    ex = paper(tmp_path, falling)
    for i, px in enumerate((95_000, 94_000)):
        ex.s["orders"][f"e{i}"] = dict(symbol="BTCUSDT", side="Buy", orderType="Limit", qty="0.01", price=str(px), positionIdx=1, t_ms=T0 - 1,
                                       stopLoss="90000", tpslMode="Full")
    ex.step(pd.Timestamp(T0 + 5000 * MIN, unit="ms", tz="UTC"))
    assert ex.s["pos"]["BTCUSDT|1"]["qty"] == 0 and "sl" not in ex.s["pos"]["BTCUSDT|1"]
    stop = ex.s["execs"][-1]
    assert stop["orderLinkId"] == "" and stop["stopOrderType"] == "StopLoss" and float(stop["execQty"]) == pytest.approx(0.02)
    assert ex.equity_usdt() == pytest.approx(5000 - 0.01 * (5000 + 4000), abs=5)


def test_entries_carry_a_stop_deeper_than_every_piece_stop_and_exits_do_not():
    dip = dict(kind="dip", phase=0, tp=96_000, stop=93_000.0, backstop=90_000.0, t_exit="x", frac=0.1, dist=0.02)
    want = {"aE": mirror.Order("aE", "BTCUSDT", "Buy", 0.01, "entry", price=95_000.0, position_idx=1, piece="a", meta=dip),
            "bE": mirror.Order("bE", "BTCUSDT", "Buy", 0.01, "entry", price=94_000.0, position_idx=1, piece="b", meta=dict(dip, backstop=88_000.0)),
            "sE": mirror.Order("sE", "BTCUSDT", "Sell", 0.01, "entry", price=99_000.0, position_idx=2, piece="s", meta=dict(kind="book", sl=104_000.0, tp=90_000.0)),
            "cS": mirror.Order("cS", "BTCUSDT", "Sell", 0.01, "stop", trigger=91_000.0, reduce_only=True, position_idx=1, piece="c")}
    stops = run.position_stops(want, {})
    out = {k: run.with_position_stop(run.to_exchange(o, INST), o, stops, INST) for k, o in want.items()}
    assert float(out["aE"]["stopLoss"]) == float(out["bE"]["stopLoss"]) == pytest.approx(88_000 * 0.995, abs=0.2)
    assert out["aE"]["tpslMode"] == "Full" and out["aE"]["slOrderType"] == "Market"
    assert float(out["sE"]["stopLoss"]) == pytest.approx(104_000 * 1.005, abs=0.2)
    assert "stopLoss" not in out["cS"]


def test_piece_stops_stay_below_the_exchange_limit_books_first():
    led = {f"d{i}": dict(symbol="BTCUSDT", side=1, qty=0.01, kind="dip", backstop=90_000 + i) for i in range(20)}
    led["b"] = dict(symbol="BTCUSDT", side=1, qty=0.01, kind="book", sl=80_000)
    want = {p + "S": mirror.Order(p + "S", "BTCUSDT", "Sell", 0.01, "stop", trigger=pc.get("backstop") or pc["sl"], reduce_only=True,
                                  position_idx=1, piece=p) for p, pc in led.items()}
    kept, dropped = run.cap_conditional_stops(want, led)
    assert len(kept) == run.MAX_COND_STOPS < 10 and "bS" in kept and "d19S" in kept and "d0S" in dropped
    assert led["d0"]["stop_shared"] and "stop_shared" not in led["d19"]
    run.cap_conditional_stops({}, led)
    assert "stop_shared" not in led["d0"]


def test_open_orders_reads_every_page(monkeypatch):
    c, seen = Bybit("k", "s"), []

    def get(path, **kw):
        seen.append(kw.get("cursor"))
        n = int(kw.get("cursor") or 0)
        rows = [dict(orderLinkId=str(i)) for i in range(n, min(n + 50, 120))]
        return dict(list=rows, nextPageCursor=str(n + 50) if n + 50 < 120 else "")
    monkeypatch.setattr(c, "get", get)
    assert [o["orderLinkId"] for o in c.open_orders()] == [str(i) for i in range(120)] and seen == [None, "50", "100"]


def test_a_repeated_page_is_an_error_and_the_cursor_is_not_encoded_twice(monkeypatch):
    """Bybit returns nextPageCursor URL-encoded; a view of the orders that silently stops at page 1 would hide the bot's own stops."""
    c, seen = Bybit("k", "s"), []

    def get(path, **kw):
        seen.append(kw.get("cursor"))
        return dict(list=[dict(orderId=str(i)) for i in range(50)], nextPageCursor="a%3A1%2Cb%3A2")
    monkeypatch.setattr(c, "get", get)
    with pytest.raises(RuntimeError, match="repeated a page"):
        c.open_orders()
    assert seen == [None, "a:1,b:2"]


def test_executions_after_a_long_downtime_are_read_week_by_week(monkeypatch):
    c, now = Bybit("k", "s"), int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
    old, day = now - 73 * 86_400_000, 86_400_000
    monkeypatch.setattr(c, "get", lambda path, startTime, endTime=None, **kw: dict(
        list=[dict(t=t) for t in range(old, now, day) if startTime <= t <= min(endTime or now, startTime + 7 * day)]))
    assert [e["t"] for e in c.executions(old)] == list(range(old, now, day))


def test_position_stop_execution_closes_the_ledger_pieces(tmp_path, monkeypatch):
    b = run.Runner.__new__(run.Runner)
    b.mode, b.dir, b.dip_cooldown_h = "paper", tmp_path, 0
    b.state = dict(links={}, last_exec_ms=1, ledger=dict(
        d1=dict(symbol="BTCUSDT", side=1, qty=0.01, kind="dip"), d2=dict(symbol="BTCUSDT", side=1, qty=0.02, kind="dip"),
        s=dict(symbol="BTCUSDT", side=-1, qty=0.03, kind="book"), e=dict(symbol="ETHUSDT", side=1, qty=0.5, kind="dip")))
    ex = [dict(execId="1", orderLinkId="", symbol="BTCUSDT", side="Sell", stopOrderType="StopLoss", execQty="0.03", execPrice="88000", execTime="5")]
    b.ex = type("X", (), {"executions": lambda self, s: ex})()
    b.sync_fills()
    b.sync_fills()  # idempotent
    q = {k: v["qty"] for k, v in b.state["ledger"].items()}
    assert q == dict(d1=0, d2=0, s=0.03, e=0.5)
    ops = [json.loads(x)["op"] for x in (tmp_path / "actions.jsonl").read_text().splitlines()]
    assert ops == ["position_stop"]


def test_random_kline_server_error_is_retried(monkeypatch):
    from bot import bybit_v5
    c, n = Bybit(), [0]
    monkeypatch.setattr(bybit_v5.time, "sleep", lambda s: None)
    monkeypatch.setattr(c.s, "get", lambda *a, **k: None)

    def check(r):
        n[0] += 1
        if n[0] < 4:
            raise bybit_v5.BybitError("10016: svc error: Get kline failed")
        return dict(list=[1])
    monkeypatch.setattr(c, "_check", check)
    assert c.public("/x")["list"] == [1] and n[0] == 4
