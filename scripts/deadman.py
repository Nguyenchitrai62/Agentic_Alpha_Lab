"""Dead-man guard: run on ANOTHER device (old phone with Termux, second PC, small VPS in Asia). Standard library only - copy this one file.

Why: when the bot machine dies, its resting entry limits stay on Bybit and keep filling with nobody managing them (PC down 2026-10-12: 76 bids,
~4x equity). Bybit's own cancel-on-disconnect is for institutional clients only. A healthy bot never keeps a dip bid longer than ~3 h 45 min
(it cancels every bid at the end of its 4h bar) or a book entry longer than 8 h (valid for two bars), so an older one proves that the bot is
gone. No heartbeat, no connection to the bot machine.

What it does: lists open USDT-perp orders every --every seconds; when an opening limit order of the bot (orderLinkId d<clock>... = dip,
b<clock>... = book; not reduce-only, no trigger price) is older than its limit it cancels ALL opening limit orders of the bot. It never opens or
closes a position and never touches stops, take-profits or orders placed by hand.

Keys: a separate Bybit sub-key with only "Contract - Orders", in the environment of THAT device: BYBIT_API_KEY, BYBIT_API_SECRET.
  python deadman.py --testnet --once        # one check, prints what it would cancel (add --act to cancel)
  python deadman.py --act --every 300       # guard the live account
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import time
import urllib.request
from urllib.parse import unquote, urlencode

MAINNET, TESTNET = "https://api.bybit.com", "https://api-testnet.bybit.com"
RECV = "10000"
BOOK_MAX_AGE = 490.0  # minutes: a book entry / add may rest two 4h bars (480)


def http(base, key, secret, method, path, params, opener=urllib.request.urlopen, now=time.time):
    ts = str(int(now() * 1000))
    payload = urlencode(sorted(params.items())) if method == "GET" else json.dumps(params, separators=(",", ":"))
    sig = hmac.new(secret.encode(), (ts + key + RECV + payload).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request(base + path + ("?" + payload if method == "GET" else ""), method=method,
                                 data=None if method == "GET" else payload.encode(),
                                 headers={"X-BAPI-API-KEY": key, "X-BAPI-TIMESTAMP": ts, "X-BAPI-RECV-WINDOW": RECV, "X-BAPI-SIGN": sig,
                                          "Content-Type": "application/json"})
    with opener(req, timeout=15) as r:
        d = json.loads(r.read())
    if d.get("retCode") != 0:
        raise RuntimeError(f"{d.get('retCode')}: {d.get('retMsg')}")
    return d.get("result") or {}


def is_entry(o) -> bool:
    mine = re.match(r"[db]\d", o.get("orderLinkId") or "")  # the bot's own dip / book entries, never an order placed by hand
    return bool(mine) and o.get("orderType") == "Limit" and not (o.get("reduceOnly") or float(o.get("triggerPrice") or 0) or o.get("stopOrderType"))


def orphaned(orders, now_ms, max_age_min):
    """All entry orders of the bot when at least one is older than its limit (dip: max_age_min, book: BOOK_MAX_AGE), else nothing."""
    entries = [o for o in orders if is_entry(o)]
    limit = lambda o: max_age_min if o["orderLinkId"][0] == "d" else max(max_age_min, BOOK_MAX_AGE)
    old = [o for o in entries if now_ms - int(o["createdTime"]) > limit(o) * 60_000]
    return entries if old else []


def check(call, max_age_min, act, now=time.time, log=print):
    orders, cursor = [], None
    for _ in range(20):
        p = dict(category="linear", settleCoin="USDT", limit="50")
        if cursor:
            p["cursor"] = unquote(cursor)  # returned URL-encoded; http() encodes it again
        res = call("GET", "/v5/order/realtime", p)
        orders += res.get("list") or []
        cursor = res.get("nextPageCursor")
        if not cursor or len(res.get("list") or []) < 50:
            break
    dead = orphaned(orders, now() * 1000, max_age_min)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now()))
    log(f"{stamp} UTC  open orders {len(orders)}, entries {sum(map(is_entry, orders))}, " +
        (f"BOT LOOKS DEAD -> {'cancelling' if act else 'would cancel'} {len(dead)} entries" if dead else "ok"))
    done = 0
    for o in dead if act else []:
        try:
            call("POST", "/v5/order/cancel", dict(category="linear", symbol=o["symbol"], orderId=o["orderId"]))
            done += 1
        except Exception as e:  # noqa: BLE001 - one failing cancel must not keep the others resting; the next check retries
            log(f"  cancel {o.get('orderLinkId') or o['orderId']} failed: {e}")
    return dead, done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--testnet", action="store_true")
    ap.add_argument("--act", action="store_true", help="really cancel (default: only report)")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--every", type=int, default=300)
    ap.add_argument("--max-age", type=float, default=240.0, help="minutes, dip bids; a healthy bot stays below ~225 (book entries: fixed 490)")
    a = ap.parse_args()
    pre = "BYBIT_TESTNET_API_" if a.testnet else "BYBIT_API_"
    key, secret = os.environ.get(pre + "KEY"), os.environ.get(pre + "SECRET")
    if not key or not secret:
        raise SystemExit(f"set {pre}KEY and {pre}SECRET in the environment of this device")
    base = TESTNET if a.testnet else MAINNET
    while True:
        try:
            check(lambda m, p, q: http(base, key, secret, m, p, q), a.max_age, a.act)
        except Exception as e:  # noqa: BLE001 - network trouble: keep guarding
            print(f"check failed: {type(e).__name__}: {e}", flush=True)
            if a.once:
                raise SystemExit(1)
        if a.once:
            return
        time.sleep(max(30, a.every))


if __name__ == "__main__":
    main()
