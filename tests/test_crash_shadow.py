"""Crash-network feed (scripts/crash_shadow.py) and its use in the paper bot (--crash-tilt)."""
import json
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import scripts.crash_shadow as cs  # noqa: E402
from bot.run import _crash_load_map, _k2_bar_of_dip  # noqa: E402
from tests.mock_bybit_v5 import MockBybitV5  # noqa: E402
from tests.test_bot_k2flag import _dip_row, _plan, _runner  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "artifacts/kaggle_crash/new/crash.npz"
NOW = pd.Timestamp("2026-12-24T10:00:30Z")


def feed(path, asof, rows):
    path.write_text(json.dumps(dict(asof=str(asof), rows=rows)))
    return path


def test_factor_by_the_cut_points():
    assert cs.factor(np.array([-1.0, 0.0, 1.0]), (-0.1, 0.4)).tolist() == [0.5, 1.0, 1.5]


def test_stale_missing_or_odd_feeds_are_ignored(tmp_path):
    row = dict(sym="BTCUSDT", clock=0, T="2026-12-24T08:00:00+00:00", rung=2.5, mult=0.5)
    ok, why = _crash_load_map(feed(tmp_path / "a.json", NOW.floor("min"), [row, {**row, "rung": 3.0, "mult": 7.0}]), NOW)
    assert why is None and list(ok.values()) == [(0.5, True)]  # a factor outside 0.5 / 1 / 1.5 is never used
    assert _crash_load_map(feed(tmp_path / "b.json", NOW - pd.Timedelta(minutes=5), [row]), NOW)[1].startswith("stale")
    assert _crash_load_map(feed(tmp_path / "c.json", NOW + pd.Timedelta(minutes=5), [row]), NOW)[1].startswith("stale")
    assert _crash_load_map(tmp_path / "none.json", NOW)[1]
    (tmp_path / "d.json").write_text("{")
    assert _crash_load_map(tmp_path / "d.json", NOW) [0] == {}


def test_bot_scales_resting_bids_and_nothing_else(monkeypatch, tmp_path):
    now = pd.Timestamp.now(tz="UTC")
    plan = _plan({"BTCUSDT": [_dip_row(rung=2.5), _dip_row(rung=3.0, lv=77000.0)], "ETHUSDT": [_dip_row(rung=2.5, lv=3000.0)]})
    bar = _k2_bar_of_dip(plan["coins"]["BTCUSDT"]["dips"][0])
    path = feed(tmp_path / "f.json", now, [dict(sym="BTCUSDT", clock=0, T=bar.isoformat(), rung=r, mult=m) for r, m in ((2.5, 0.5), (3.0, 1.5))])
    r = _runner(monkeypatch, tmp_path, plan, MockBybitV5(), crash_tilt=str(path))
    out = r._crash_scaled_plan(plan, now, {})
    a, b = out["coins"]["BTCUSDT"]["dips"], plan["coins"]["BTCUSDT"]["dips"]
    assert [x["size_frac"] for x in a] == [0.04, pytest.approx(0.12)] and [x["size_frac"] for x in b] == [0.08, 0.08]  # the plan itself is not changed
    assert out["coins"]["ETHUSDT"] == plan["coins"]["ETHUSDT"]  # no row for it: x1
    import bot.mirror as mirror
    pid = mirror.dip_pid(0, "BTCUSDT", 2.5, bar)
    assert r._crash_scaled_plan(plan, now, {pid: {}})["coins"]["BTCUSDT"]["dips"][0]["size_frac"] == 0.08  # already filled: untouched
    feed(path, now - pd.Timedelta(minutes=10), [])
    assert r._crash_scaled_plan(plan, now, {}) is plan  # stale: normal sizes


@pytest.mark.skipif(not (STORE.exists() and cs.MODEL.exists() and (cs.CACHE / "BTCUSDT_1m.parquet").exists()), reason="local research data")
def test_live_inputs_equal_the_research_inputs():
    d = dict(np.load(STORE))
    names = [str(x) for x in d["names"]]
    t = pd.to_datetime(d["fill"] * 60, unit="s", utc=True)
    k1 = {}
    for s in cs.SYMS:
        m = pd.read_parquet(cs.CACHE / f"{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close", "quote_volume", "taker_buy_quote_volume"])
        m.columns = ["t", *cs.COLS]
        m["t"] = pd.to_datetime(m["t"], utc=True)
        k1[s] = m.drop_duplicates("t").set_index("t").sort_index().astype("float64")
    first = max(m.index[0] for m in k1.values())
    from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached  # noqa: F401  (hourly opens come from the shared store, read directly here)
    h = pd.DataFrame({s: (lambda x: x.assign(t=pd.to_datetime(x["open_time"], utc=True)).drop_duplicates("t").set_index("t")["open"].astype("float64"))(
        pd.read_parquet(cs.CACHE / f"{s}_1h.parquet")) for s in cs.SYMS}).sort_index()
    ok = np.flatnonzero((t > first + pd.Timedelta(days=9)) & (t > h.index[0] + pd.Timedelta(days=242)))
    if not len(ok):
        pytest.skip("hourly store too short for the 180-day median")
    for i in np.random.default_rng(1).choice(ok, min(6, len(ok)), replace=False):
        now, c = t[i], int(d["clock"][i])
        opens = {k: h[(h.index.hour - k) % 4 == 0].loc[:now] for k in range(4)}
        q, tab, key = cs.inputs({s: m.loc[now - pd.Timedelta(days=9):now - cs.MIN] for s, m in k1.items()}, opens, now)
        j = key.index((names[d["coin"][i]], c, pd.Timestamp(int(d["T"][i]) * 60, unit="s", tz="UTC"), int(d["rung"][i])))
        assert np.abs(q[j] - d["q"][i].astype("float32")).max() < 0.02
        assert np.abs(tab[j] - d["tab"][i]).max() < 0.02


def test_bot_amends_a_resting_bid_when_its_factor_changes(monkeypatch, tmp_path):
    plan, mock = _plan({"BTCUSDT": [_dip_row(rung=2.5, frac=0.4)]}), MockBybitV5()
    bar = _k2_bar_of_dip(plan["coins"]["BTCUSDT"]["dips"][0])
    row = lambda m: [dict(sym="BTCUSDT", clock=0, T=bar.isoformat(), rung=2.5, mult=m)]
    path = tmp_path / "f.json"
    r = _runner(monkeypatch, tmp_path, plan, mock, crash_tilt=str(path), corr=True)
    qty = []
    for m in (1.0, 0.5, 1.5):
        feed(path, pd.Timestamp.now(tz="UTC"), row(m))
        r.cycle()
        o = [x for x in r.ex.open_orders() if x["side"] == "Buy" and not x.get("reduceOnly")]
        assert len(o) == 1  # amended in place, never a second bid
        qty.append(float(o[0]["qty"]))
    assert qty[1] == pytest.approx(qty[0] * 0.5, rel=0.1) and qty[2] == pytest.approx(qty[0] * 1.5, rel=0.1)


def test_far_bids_get_the_factor_on_the_order_but_not_in_the_budget(monkeypatch, tmp_path):
    """Five raised bids would not fit the 26 % budget together; far from the price they must all stay on the exchange."""
    import bot.mirror as mirror
    now = pd.Timestamp.now(tz="UTC")
    dips = [_dip_row(rung=k, lv=80000.0 - 500 * i, frac=0.21) for i, k in enumerate((2.5, 3.0, 3.5, 4.0, 5.0))]
    plan = _plan({"BTCUSDT": dips})
    bar = _k2_bar_of_dip(dips[0])
    rows = lambda gap: [dict(sym="BTCUSDT", clock=0, T=bar.isoformat(), rung=d["rung"], mult=1.5, gap=gap) for d in dips]
    r = _runner(monkeypatch, tmp_path, plan, MockBybitV5(), crash_tilt=str(tmp_path / "f.json"))
    qty = {}
    for name, gap in (("normal", None), ("far", 3.0), ("near", 1.0)):
        feed(tmp_path / "f.json", now, rows(gap) if gap else [])
        want = mirror.desired(r._crash_scaled_plan(plan, now, {}), now, 10000.0, {})
        qty[name] = sorted(o.qty for o in want.values() if o.kind == "entry")
    assert len(qty["normal"]) == len(qty["far"]) > len(qty["near"])
    assert qty["far"] == [pytest.approx(1.5 * q) for q in qty["normal"]]


def test_k12e_feed_has_its_own_file_and_needs_good_cut_points(tmp_path, monkeypatch):
    c = tmp_path / "cut.json"
    assert cs.load_cut(c) is None  # not written yet: no K12E feed, its bot keeps x1
    for bad in ("{", '{"cut": [0.4, 0.1]}', '{"cut": [NaN, 0.2]}', '{"cut": [0.1]}'):
        c.write_text(bad)
        assert cs.load_cut(c) is None
    c.write_text('{"cut": [0.1, 0.4]}')
    assert cs.load_cut(c) == (0.1, 0.4)
    monkeypatch.setattr(cs, "OUT", tmp_path / "one.json")
    monkeypatch.setattr(cs, "LOG", tmp_path / "one.jsonl")
    now = pd.Timestamp("2026-12-25 10:20", tz="UTC")
    key = [("BTCUSDT", 0, pd.Timestamp("2026-12-25 08:00", tz="UTC"), r) for r in range(3)]
    p = np.array([0.05, 0.2, 0.5])
    cs.write(now, key, p, (0.0, 0.1), {}, p)
    cs.write(now, key, p, (0.1, 0.4), {}, p, tmp_path / "two.json", tmp_path / "two.jsonl", "a + b")
    a, b = (json.loads((tmp_path / f).read_text()) for f in ("one.json", "two.json"))
    assert [r["mult"] for r in a["rows"]] == [1.0, 1.5, 1.5] and a["model"] == cs.MODEL.name
    assert [r["mult"] for r in b["rows"]] == [0.5, 1.0, 1.5] and b["model"] == "a + b"
