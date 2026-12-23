import importlib.util
from pathlib import Path

s = importlib.util.spec_from_file_location("deadman", Path(__file__).resolve().parents[1] / "scripts/deadman.py")
dm = importlib.util.module_from_spec(s)
s.loader.exec_module(dm)
NOW = 1_800_000_000.0


def order(i, age_min, **kw):
    return dict(dict(orderId=str(i), orderLinkId=f"d1BTC{i}E", symbol="BTCUSDT", orderType="Limit", reduceOnly=False, triggerPrice="", stopOrderType="",
                     createdTime=str(int((NOW - age_min * 60) * 1000))), **kw)


def fake(orders, fail=()):
    sent = []

    def call(method, path, p):
        if method == "GET":
            n = int(p.get("cursor") or 0)
            return dict(list=orders[n:n + 50], nextPageCursor=str(n + 50) if n + 50 < len(orders) else "")
        sent.append((path, p["orderId"]))
        if p["orderId"] in fail:
            raise RuntimeError("busy")
        return {}
    return call, sent


def run(orders, act=True, **kw):
    call, sent = fake(orders, **kw)
    dead, done = dm.check(call, 240, act, now=lambda: NOW, log=lambda *_: None)
    return dead, done, sent


def test_book_entries_rest_two_bars_and_manual_orders_are_nobodys_business():
    """A third of the book entries rest longer than 4 h (valid 8 h): with one limit for all the guard cancelled a healthy bot's orders."""
    book, dips, manual = order("bk", 478, orderLinkId="b0ETHhub5E"), [order(i, 60) for i in range(3)], order("me", 9000, orderLinkId="")
    assert run([book, manual, *dips]) == ([], 0, [])
    book = order("bk", 495, orderLinkId="b0ETHhub5E")
    assert {i for _, i in run([book, manual, *dips])[2]} == {"bk", "0", "1", "2"}


def test_healthy_bot_is_left_alone():
    assert run([order(i, 224) for i in range(80)]) == ([], 0, [])


def test_dead_bot_loses_every_entry_on_every_page_but_no_protection():
    protect = [order("tp", 5000, reduceOnly=True), order("sl", 5000, orderType="Market", triggerPrice="1", reduceOnly=True),
               order("psl", 5000, stopOrderType="StopLoss")]
    dead, done, sent = run(protect + [order(i, 100) for i in range(60)] + [order("old", 241)])
    assert done == 61 and {i for _, i in sent} == {str(i) for i in range(60)} | {"old"} and {p for p, _ in sent} == {"/v5/order/cancel"}


def test_report_only_and_failed_cancel():
    assert run([order(1, 300)], act=False)[1:] == (0, [])
    dead, done, sent = run([order(1, 300), order(2, 1)], fail=("1",))
    assert len(sent) == 2 and done == 1


def test_request_is_signed_like_the_bot_client():
    from bot.bybit_v5 import RECV_WINDOW, sign
    got = {}

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"retCode":0,"result":{"list":[]}}'

    def opener(req, timeout):
        got["req"] = req
        return R()
    dm.http("https://x", "k", "s", "GET", "/p", dict(b="2", a="1"), opener=opener, now=lambda: 1.5)
    assert got["req"].full_url == "https://x/p?a=1&b=2" and got["req"].get_header("X-bapi-sign") == sign("s", "1500", "k", RECV_WINDOW, "a=1&b=2")
