"""Restart/gap recovery without network access or writes to research artifacts."""

import importlib
import importlib.util
import json
import time
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from test_web_backend import backend
from agentic_alpha_lab.data.coverage import missing_ranges, require_closed_coverage

ROOT = Path(__file__).resolve().parents[1]


def script(name):
    spec = importlib.util.spec_from_file_location(name + "_gap_test", ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def freeze(monkeypatch, module, at):
    class Clock(datetime):
        current = pd.Timestamp(at).to_pydatetime()

        @classmethod
        def now(cls, tz=None):
            return cls.current if tz else cls.current.replace(tzinfo=None)

    monkeypatch.setattr(module, "datetime", Clock)
    return Clock


def test_gap_ranges_include_prefix_interior_tail_and_ignore_forming_bar():
    assert missing_ranges([20, 20, 40, 70], 0, 60, 10) == [(0, 10), (30, 30), (50, 60)]
    assert missing_ranges([], 0, 20, 10) == [(0, 20)]
    assert missing_ranges([], 20, 10, 10) == []
    with pytest.raises(ValueError, match="grid"):
        missing_ranges([11], 0, 20, 10)


def test_closed_coverage_rejects_missing_minute_but_not_future():
    start = pd.Timestamp("2026-10-02T00:00:00Z")
    frame = pd.DataFrame({"open_time": pd.date_range(start, periods=3, freq="min")})
    require_closed_coverage(frame, start, start + pd.Timedelta(minutes=3, seconds=20), "1min")
    with pytest.raises(RuntimeError, match="Missing closed"):
        require_closed_coverage(frame.drop(index=1), start, start + pd.Timedelta(minutes=3), "1min")


@pytest.mark.parametrize("interval", ["4h", "1h", "1d"])
def test_candles_repair_old_interior_and_tail_gaps(backend, monkeypatch, interval):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    source = importlib.import_module("agentic_alpha_lab.data.binance_usdm")
    clock = freeze(monkeypatch, pipe, "2026-10-02T12:02:00Z")
    step = pipe.INTERVALS[interval]
    first = pipe._ms("2026-09-01T00:00:00Z")
    last = pipe._ms(clock.current) // step * step - step
    monkeypatch.setattr(pipe, "SYMS", ["BTCUSDT"])
    monkeypatch.setattr(pipe, "INTERVALS", {interval: step})
    monkeypatch.setattr(pipe, "HISTORY_START", {interval: "2026-09-01"})
    with db.write() as c:
        c.executemany("INSERT INTO candles VALUES(?,?,?,?,?,?,?,?)",
                      [("BTCUSDT", interval, t, 1, 2, .5, 1.5, 10) for t in (first, first + 2 * step, last - step)])
    fetched = []

    def fetch(sym, iv, start, end, **kwargs):
        a, b = pipe._ms(start), min(pipe._ms(end), last + step)
        fetched.append((a, b))
        return pd.DataFrame({"open_time": pd.to_datetime(list(range(a, b, step)), unit="ms", utc=True),
                             "open": 1, "high": 2, "low": .5, "close": 1.5, "volume": 10})

    monkeypatch.setattr(source, "fetch_klines", fetch)
    pipe.job_candles()
    assert [r["t"] for r in db.rows("SELECT t FROM candles ORDER BY t")] == list(range(first, last + step, step))
    assert db.kv_get("pipeline_candle_check")["status"] == "complete"
    assert any(b - a > 14 * 86400_000 for a, b in fetched)
    # A deletion at the start must still be found after its original boundary was persisted.
    with db.write() as c:
        c.execute("DELETE FROM candles WHERE t IN (?, ?)", (first, first + step))
    pipe.job_candles()
    assert db.one("SELECT MIN(t) AS t FROM candles")["t"] == first


def test_candles_cannot_claim_success_when_source_leaves_gaps(backend, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    source = importlib.import_module("agentic_alpha_lab.data.binance_usdm")
    freeze(monkeypatch, pipe, "2026-10-02T12:02:00Z")
    monkeypatch.setattr(pipe, "SYMS", ["BTCUSDT"])
    monkeypatch.setattr(pipe, "INTERVALS", {"4h": pipe.H4_MS})
    monkeypatch.setattr(pipe, "HISTORY_START", {"4h": "2026-10-02"})
    monkeypatch.setattr(source, "fetch_klines", lambda *a, **kw: pd.DataFrame({
        "open_time": [pd.Timestamp("2026-10-02T00:00:00Z")],
        "open": [1], "high": [2], "low": [.5], "close": [1.5], "volume": [10]}))
    with pytest.raises(RuntimeError, match="missing closed candles remain"):
        pipe.job_candles()
    assert not db.kv_get("pipeline_candle_check")


@pytest.mark.parametrize("failed", ["candles", "aggflow", "backfill", "shadow"])
def test_failed_prerequisite_blocks_plans_and_records_failure(backend, monkeypatch, failed):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    calls = []
    monkeypatch.setattr(pipe, "ensure_data", lambda **kw: calls.append("check") or {"message": "data check: nothing missing"})
    names = ["candles", "aggflow", "backfill", "shadow", "trade_plan"]
    for name, attr in zip(names, ["job_candles", "job_aggflow", "job_backfill", "job_shadow_fast", "job_trade_plan"]):
        def run(name=name):
            calls.append(name)
            if name == failed:
                raise RuntimeError("source unavailable")
            return "ok"
        monkeypatch.setattr(pipe, attr, run)
    with pytest.raises(RuntimeError, match=failed):
        pipe.job_cycle()
    assert calls == ["check"] + names[:names.index(failed) + 1]
    assert db.kv_get("pipeline_input_check")["failed_step"] == failed


def test_periodic_refresh_checks_full_cycle_and_releases_lock(backend, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    calls = []
    monkeypatch.setattr(pipe, "ensure_data", lambda **kw: calls.append("ensure_data") or {"message": "ok"})
    for attr in ["job_candles", "job_aggflow", "job_backfill", "job_shadow_fast", "job_trade_plan"]:
        monkeypatch.setattr(pipe, attr, lambda attr=attr: calls.append(attr) or "ok")
    assert pipe.refresh_candles_quietly()
    assert calls == ["ensure_data", "job_candles", "job_aggflow", "job_backfill", "job_shadow_fast", "job_trade_plan"]
    assert db.kv_get("pipeline_input_check")["status"] == "complete"
    monkeypatch.setattr(pipe, "job_candles", lambda: (_ for _ in ()).throw(RuntimeError("gap")))
    assert not pipe.refresh_candles_quietly()
    assert pipe._job_lock.acquire(blocking=False)
    try:
        assert not pipe.refresh_candles_quietly()
    finally:
        pipe._job_lock.release()


def test_backfill_and_flow_nonzero_exit_propagate(backend, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    calls = []
    def fail(cmd, **kw):
        calls.append(cmd)
        return SimpleNamespace(returncode=1, stderr="missing input", stdout="error")
    monkeypatch.setattr(pipe.subprocess, "run", fail)
    with pytest.raises(RuntimeError, match="backfill failed"):
        pipe.job_backfill()
    with pytest.raises(RuntimeError, match="aggflow incomplete"):
        pipe.job_aggflow()
    assert len(calls) == 3  # backfill, archive and the live feed (fill + order level in one process)
    assert not db.kv_get("aggflow_archive_day")


@pytest.mark.parametrize("failure", ["stale", "history"])
def test_stale_or_unstored_plan_does_not_complete_but_other_four_run(backend, tmp_path, monkeypatch, failure):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    history = importlib.import_module("backend.history_tm")
    folder = tmp_path / "artifacts/research/advisor_shadow"
    folder.mkdir(parents=True)
    slot = db.now_ms() // pipe.H4_MS * pipe.H4_MS
    for name in pipe.catalog.PIPELINES:
        t = slot - pipe.H4_MS if name == "v301" and failure == "stale" else slot
        (folder / f"trade_plan_{name}.json").write_text(json.dumps({
            "decision_bar": str(pd.Timestamp(t, unit="ms", tz="UTC")), "coins": {}, "net_return_pct": 0, "bars": []}))
    monkeypatch.setattr(pipe, "ROOT", tmp_path)
    calls = []
    def run(cmd, **kw):
        calls.append(cmd[cmd.index("--candidate") + 1])
        return SimpleNamespace(returncode=0, stderr="")
    def store(name, *a):
        if name == "v301" and failure == "history":
            raise RuntimeError("history transaction failed")
    monkeypatch.setattr(pipe.subprocess, "run", run)
    monkeypatch.setattr(history, "store_paper", store)
    monkeypatch.setattr(pipe.multiphase, "refresh", lambda db_, slot=None: calls.append("v376_R2_4P")
                        or db_.kv_set("plan_status_v376", {"completed_slot": slot, "completed_at": db_.now_ms()}) or "ok")
    with pytest.raises(RuntimeError, match="v301"):
        pipe.job_trade_plan()
    assert len(calls) == len(pipe.catalog.plan_pipes())
    assert not db.kv_get("plan_status_v301") and not db.kv_get("trade_plan_v301")
    assert all(db.kv_get(f"plan_status_{p}")["completed_slot"] == slot for p in pipe.catalog.plan_pipes() if p != "v301")
    assert pipe.plan_order(slot)[0] == "v301"


class StopScheduler(BaseException):
    pass


def test_startup_always_checks_and_resume_crossing_closes_runs_immediately(backend, monkeypatch):
    _, db, _ = backend
    server = importlib.import_module("backend.server")
    clock = freeze(monkeypatch, server, "2026-10-02T00:02:00Z")
    monkeypatch.setattr(db, "now_ms", lambda: int(clock.current.timestamp() * 1000))
    monkeypatch.setattr(server, "_keep_awake", lambda: None)
    monkeypatch.setattr(server, "_cycle_incomplete", lambda t: False)
    events = []
    def run(trigger):
        events.append(trigger)
        if len(events) > 1:
            raise StopScheduler()
    monkeypatch.setattr(server, "_startup_check", lambda: run("startup"))
    def sleep(seconds):
        assert events == ["startup"]  # inspection happened before the first wait
        clock.current += timedelta(hours=8)
    monkeypatch.setattr(server, "_run_cycle_until_done", run)
    monkeypatch.setattr(server.time, "sleep", sleep)
    with pytest.raises(StopScheduler):
        server._scheduler()
    assert events == ["startup", "scheduler"]


def test_startup_error_retries_instead_of_killing_scheduler(backend, monkeypatch):
    server = importlib.import_module("backend.server")
    monkeypatch.setattr(server, "_keep_awake", lambda: None)
    events = []
    def run(trigger):
        events.append(trigger)
        if len(events) == 1:
            raise RuntimeError("DB temporarily busy")
        raise StopScheduler()
    sleeps = []
    monkeypatch.setattr(server, "_run_cycle_until_done", run)
    monkeypatch.setattr(server, "_startup_check", lambda: run("startup"))
    monkeypatch.setattr(server.time, "sleep", sleeps.append)
    with pytest.raises(StopScheduler):
        server._scheduler()
    assert events == ["startup", "startup"] and sleeps == [60]


def test_due_cycle_requires_all_five_stored_plans(backend):
    _, db, _ = backend
    server = importlib.import_module("backend.server")
    slot = server.pipeline._ms("2026-10-02T08:00:00Z")
    assert server._due_slot(slot) == slot - server.pipeline.H4_MS
    now = slot + server.SETTINGS.schedule_offset_minutes * 60_000
    assert server._due_slot(now) == slot and server._cycle_incomplete(now)
    for name in server.catalog.PIPELINES:
        db.kv_set(f"plan_status_{name}", {"completed_slot": slot})
        db.kv_set(f"trade_plan_{name}", {"decision_bar": "present"})
    assert not server._cycle_incomplete(now)
    db.kv_set("trade_plan_v315", {})
    assert server._cycle_incomplete(now)


def shadow_fixture(monkeypatch, tmp_path, at="2026-10-25T00:02:00Z"):
    mod = script("advisor_shadow")
    monkeypatch.setattr(mod, "LOG", tmp_path / "shadow.jsonl")
    freeze(monkeypatch, mod, at)
    monkeypatch.setattr(mod, "FAST", (("fake_advisor", "v240_O1"),))
    return mod


def test_fresh_shadow_repairs_beyond_14_days_including_latest_and_is_idempotent(tmp_path, monkeypatch):
    mod = shadow_fixture(monkeypatch, tmp_path)
    calls = []
    def advise():
        t = os.environ["ADVISOR_ASOF"]
        calls.append(t)
        return {"candidate": "v240_O1", "decision_bar_close": t,
                "perp_weight": {"BTCUSDT": .1}, "spot_weight": {"BTCUSDT": 0}}
    monkeypatch.setattr(mod, "_member", lambda *a: SimpleNamespace(advise=advise))
    monkeypatch.setenv("ADVISOR_ASOF", "preserve-me")
    mod.LOG.write_text('{"partial":')
    assert mod.backfill() == 0
    rows = mod._read_rows()
    assert pd.Timestamp(rows[0]["decision_bar_close"]) == pd.Timestamp(mod.PAPER_STARTS["v240_O1"])
    assert pd.Timestamp(rows[-1]["decision_bar_close"]) == pd.Timestamp("2026-10-24T23:59:59.999Z")
    assert len(rows) > 14 * 6 and all(r["asof"] for r in rows)
    assert rows[0]["mode"] == "backfill" and rows[-1]["mode"] == "prospective"
    assert os.environ["ADVISOR_ASOF"] == "preserve-me"
    n = len(calls)
    assert mod.backfill() == 0 and len(calls) == n
    # The repaired log must also be consumable by the paper replay despite the partial line.
    forward = script("forward_v205")
    monkeypatch.setattr(forward, "ROOT", tmp_path)
    folder = tmp_path / "artifacts/research/advisor_shadow"
    folder.mkdir(parents=True)
    (folder / "shadow.jsonl").write_text(mod.LOG.read_text())
    assert len(forward.live_books("v240_O1")) == len(rows)


def test_failed_shadow_row_is_retried_and_not_counted_as_complete(tmp_path, monkeypatch):
    mod = shadow_fixture(monkeypatch, tmp_path, "2026-09-28T12:02:00Z")
    calls = []
    def advise():
        calls.append(os.environ["ADVISOR_ASOF"])
        if len(calls) == 1:
            raise RuntimeError("source temporarily missing")
        return {"candidate": "v240_O1", "decision_bar_close": os.environ["ADVISOR_ASOF"],
                "perp_weight": {}, "spot_weight": {}}
    monkeypatch.setattr(mod, "_member", lambda *a: SimpleNamespace(advise=advise))
    monkeypatch.delenv("ADVISOR_ASOF", raising=False)
    assert mod.backfill() == 1
    assert mod.backfill() == 0
    assert len(calls) == 3 and calls[-1] == calls[0]
    assert "ADVISOR_ASOF" not in os.environ


@pytest.mark.parametrize("alive", [True, False])
def test_shadow_lock_uses_process_liveness_not_age(tmp_path, monkeypatch, alive):
    mod = shadow_fixture(monkeypatch, tmp_path)
    lock = tmp_path / "run.lock"
    lock.write_text("12345")
    os.utime(lock, (1, 1))
    monkeypatch.setattr(mod, "_pid_alive", lambda pid: alive)
    calls = []
    monkeypatch.setattr(mod, "main", lambda: calls.append(True) or 0)
    assert mod._locked_main() == (3 if alive else 0)
    assert bool(calls) != alive and lock.exists() == alive


def test_pid_liveness_query_does_not_terminate_current_process():
    assert script("advisor_shadow")._pid_alive(os.getpid())


def test_flow_backlog_fails_the_job_so_no_plan_uses_partial_flow(backend, monkeypatch):
    _, db, _ = backend
    from backend import pipeline as pipe

    monkeypatch.setattr(pipe, "_run_streaming", lambda cmd, **kw: pipe.subprocess.CompletedProcess(
        cmd, 1, "", "BTCUSDT update failed: BTCUSDT: live flow backlog remains after 400 calls; cursor saved for retry"))
    with pytest.raises(RuntimeError, match="aggflow incomplete.*backlog remains"):
        pipe.job_aggflow(archive=False)


def test_streaming_child_that_hangs_silently_is_killed_at_the_timeout():
    import sys
    import time
    from backend import pipeline as pipe

    t0 = time.time()
    with pytest.raises(pipe.subprocess.TimeoutExpired):
        pipe._run_streaming([sys.executable, "-c", "import time; time.sleep(60)"], timeout=2)
    assert time.time() - t0 < 20
    ok = pipe._run_streaming([sys.executable, "-c", "print('a'); print('b')"], timeout=30)
    assert ok.returncode == 0 and ok.stdout == "a\nb"


def test_both_flow_stores_use_one_download_and_equal_separate_runs(tmp_path, monkeypatch):
    import numpy as np
    import requests
    mod = script("aggflow_live")
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    arch = pd.DataFrame(0.0, index=[closed - pd.Timedelta(hours=8)], columns=mod.COLS)
    monkeypatch.setattr(mod, "FLOW_CHECK_START", arch.index.min())
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    monkeypatch.setattr(mod, "MAX_CALLS", 2)
    rng, t0 = np.random.default_rng(1), int((closed - pd.Timedelta(hours=4)).timestamp() * 1000)
    step = 4 * 3600_000 // 5300  # 5600 trades: the last ones are after the bar close, so the closed bar is complete
    trades = [{"a": i, "T": t0 + (i // 3) * 3 * step, "p": "100", "q": str(float(rng.integers(1, 30000))), "m": bool(rng.integers(0, 2))} for i in range(5600)]
    calls = []

    class Session:
        def get(self, url, params=None, **kw):
            r = requests.Response()
            r.status_code = 200
            if "fromId" in params:
                calls.append(params["fromId"])
                r._content = json.dumps(trades[params["fromId"]:params["fromId"] + 1000]).encode()
            else:
                r._content = json.dumps(trades[:1]).encode()
            return r

    def states(folder):
        return [json.loads((folder / d / "live_state_BTCUSDT.json").read_text()) for d in ("fills", "orders")]

    got = {}
    for name in ("both", "separate"):
        for d, attr in (("fills", "OUT"), ("orders", "OUT_ORDERS")):
            (tmp_path / name / d).mkdir(parents=True)
            monkeypatch.setattr(mod, attr, tmp_path / name / d)
        calls.clear()
        if name == "both":
            mod.update_both("BTCUSDT", Session())
        else:
            for orders in (False, True):
                for _ in range(8):
                    try:
                        mod.update("BTCUSDT", Session(), orders)
                        break
                    except RuntimeError as e:
                        assert "backlog remains" in str(e)
        got[name] = ([{k: s[k] for k in ("last_id", "buckets", "closed_coverage_complete")} for s in states(tmp_path / name)], len(calls))
    assert got["both"][0] == got["separate"][0] and all(s["closed_coverage_complete"] for s in got["both"][0])
    assert got["separate"][1] == 12 and got["both"][1] == 7  # 5 full pages once + the short last page twice


def test_flow_call_cap_covers_a_normal_4h_bar():
    assert script("aggflow_live").MAX_CALLS >= 400


def test_flow_backlog_persists_cursor_and_fails_until_closed_data_is_reached(tmp_path, monkeypatch):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    monkeypatch.setattr(mod, "MAX_CALLS", 1)
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    arch = pd.DataFrame(0.0, index=[closed - pd.Timedelta(hours=8)], columns=mod.COLS)
    monkeypatch.setattr(mod, "FLOW_CHECK_START", arch.index.min())
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    old_ms = int((closed - pd.Timedelta(hours=4)).timestamp() * 1000)
    def trade(i, t):
        return {"a": i, "T": t, "p": "100", "q": "1", "m": False}
    batches = [[trade(10, old_ms)], [trade(i, old_ms + i) for i in range(10, 1010)],
               [trade(1010, int(closed.timestamp() * 1000) + 1)]]
    params = []
    class Session:
        def get(self, url, **kw):
            params.append(kw["params"])
            return SimpleNamespace(json=lambda: batches.pop(0), status_code=200, headers={}, raise_for_status=lambda: None)
    with pytest.raises(RuntimeError, match="backlog remains"):
        mod.update("BTCUSDT", Session())
    state = tmp_path / "live_state_BTCUSDT.json"
    assert json.loads(state.read_text())["closed_coverage_complete"] is False
    assert json.loads(state.read_text())["last_id"] == 1009
    mod.update("BTCUSDT", Session())
    assert params[-1]["fromId"] == 1010
    assert json.loads(state.read_text())["closed_coverage_complete"] is True


def test_short_rest_response_does_not_hide_missing_live_bars(tmp_path, monkeypatch):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    arch = pd.DataFrame(0.0, index=[closed - pd.Timedelta(hours=12)], columns=mod.COLS)
    monkeypatch.setattr(mod, "FLOW_CHECK_START", arch.index.min())
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    old_ms = int((closed - pd.Timedelta(hours=8)).timestamp() * 1000)
    payload = [{"a": 10, "T": old_ms, "p": "100", "q": "1", "m": False}]
    session = SimpleNamespace(get=lambda *a, **kw: SimpleNamespace(json=lambda: payload, status_code=200,
                                                                  headers={}, raise_for_status=lambda: None))
    with pytest.raises(RuntimeError, match="backlog remains"):
        mod.update("BTCUSDT", session)
    assert json.loads((tmp_path / "live_state_BTCUSDT.json").read_text())["closed_coverage_complete"] is False


def test_refreshed_archive_replaces_cursor_from_old_downtime(tmp_path, monkeypatch):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    arch = pd.DataFrame(0.0, index=[closed - pd.Timedelta(hours=4)], columns=mod.COLS)
    monkeypatch.setattr(mod, "FLOW_CHECK_START", arch.index.min())
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    state = tmp_path / "live_state_BTCUSDT.json"
    state.write_text(json.dumps({"last_id": 7, "updated_at": str(closed - pd.Timedelta(days=5))}))
    params = []
    class Session:
        def get(self, url, **kw):
            params.append(kw["params"])
            return SimpleNamespace(json=lambda: [])
    mod.update("BTCUSDT", Session())
    assert params[0]["startTime"] == int(closed.timestamp() * 1000)
    assert "fromId" not in params[0]


def test_flow_partial_cursor_rebuilds_from_archive_and_writes_atomically(tmp_path, monkeypatch):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    arch = pd.DataFrame(0.0, index=[closed - pd.Timedelta(hours=8)], columns=mod.COLS)
    monkeypatch.setattr(mod, "FLOW_CHECK_START", arch.index.min())
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    state = tmp_path / "live_state_BTCUSDT.json"
    state.write_text('{"last_id":')
    ms = int((closed-pd.Timedelta(hours=4)).timestamp()*1000)
    payload = [{"a": 10, "T": ms, "p": "100", "q": "1", "m": False}]
    params = []
    def get(url, **kw):
        params.append(kw["params"])
        return SimpleNamespace(json=lambda: payload, status_code=200, headers={}, raise_for_status=lambda: None)
    mod.update("BTCUSDT", SimpleNamespace(get=get))
    assert params[0]["startTime"] == ms and params[1]["fromId"] == 10
    assert json.loads(state.read_text())["closed_coverage_complete"]
    before = state.read_text()
    def fail_dump(*a):
        raise RuntimeError("writer interrupted")
    monkeypatch.setattr(mod.json, "dump", fail_dump)
    with pytest.raises(RuntimeError, match="writer interrupted"):
        mod._save_state(state, {})
    assert state.read_text() == before and not list(tmp_path.glob("*.tmp"))


def test_old_research_flow_gaps_do_not_block_frozen_paper_window(tmp_path, monkeypatch):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    closed = pd.Timestamp.now(tz="UTC").floor("4h")
    recent = pd.date_range(mod.FLOW_CHECK_START, closed - pd.Timedelta(hours=4), freq="4h")
    times = pd.DatetimeIndex([pd.Timestamp("2022-01-01", tz="UTC")]).append(recent)
    arch = pd.DataFrame(0.0, index=times, columns=mod.COLS)
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    session = SimpleNamespace(get=lambda *a, **kw: SimpleNamespace(json=lambda: []))
    assert "no trades" in mod.update("BTCUSDT", session)


@pytest.mark.parametrize("empty", [True, False])
def test_flow_rejects_missing_archive_or_interior_gap(tmp_path, monkeypatch, empty):
    mod = script("aggflow_live")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    arch = pd.DataFrame(columns=mod.COLS) if empty else pd.DataFrame(
        0.0, index=pd.to_datetime(["2026-09-28T00:00:00Z", "2026-09-28T08:00:00Z"]), columns=mod.COLS)
    monkeypatch.setattr(mod, "_archive", lambda *a: arch)
    with pytest.raises(RuntimeError, match="archive"):
        mod.update("BTCUSDT", SimpleNamespace())


def test_archive_refetches_missing_manifest_rows_without_doubling_flow(tmp_path, monkeypatch):
    mod = script("fetch_aggtrades_flow")
    monkeypatch.setattr(mod, "OUT", tmp_path)
    month = "data/futures/um/monthly/aggTrades/BTCUSDT/BTCUSDT-2026-09.zip"
    day = "data/futures/um/daily/aggTrades/BTCUSDT/BTCUSDT-2026-10-01.zip"
    times = pd.date_range("2026-09-01", "2026-10-01T20:00:00", freq="4h", tz="UTC")
    complete = pd.DataFrame({"buy_lt10k": 10.0}, index=times)
    broken = complete.drop(times[10])
    broken.to_parquet(tmp_path / "BTCUSDT_flow_4h.parquet")
    manifest = tmp_path / "manifest_BTCUSDT.json"
    manifest.write_text(json.dumps({"done": {"BTCUSDT": [month.rsplit("/", 1)[-1], day.rsplit("/", 1)[-1]]}}))
    monkeypatch.setattr(mod, "keys", lambda prefix: [month] if "monthly" in prefix else [day])
    downloads = []
    def fetch(url, **kw):
        downloads.append(url)
        return SimpleNamespace(read=lambda: b"fake-archive")
    monkeypatch.setattr(mod.urllib.request, "urlopen", fetch)
    monkeypatch.setattr(mod, "aggregate", lambda raw, store: complete.loc[complete.index.month == 9])
    mod.run("BTCUSDT")
    repaired = pd.read_parquet(tmp_path / "BTCUSDT_flow_4h.parquet")
    assert len(downloads) == 1 and month in downloads[0]
    assert repaired.equals(complete)
    mod.run("BTCUSDT")
    assert len(downloads) == 1
    assert not mod.source_complete(complete.drop(times[-1]), day)


@pytest.mark.parametrize("kind", ["coinbase", "spot"])
@pytest.mark.parametrize("partial", [False, True])
def test_coinbase_and_spot_repair_interior_and_long_tail_with_pagination(tmp_path, monkeypatch, kind, partial):
    mod = script("coinbase_spot_update")
    monkeypatch.setattr(mod, "CB", tmp_path)
    monkeypatch.setattr(mod, "SP", tmp_path)
    step = pd.Timedelta(hours=1 if kind == "coinbase" else 4)
    now = pd.Timestamp.now(tz="UTC").floor("h" if kind == "coinbase" else "4h")
    start = now - 1010 * step
    monkeypatch.setattr(mod, "CHECK_START", start)
    path = tmp_path / ("BTC-USD_1h.parquet" if kind == "coinbase" else "BTCUSDT_spot_4h.parquet")
    old = pd.DataFrame({"open_time": [start, start + 2 * step], "open": 1.0, "high": 2.0, "low": .5,
                        "close": 1.5, "volume": 10.0})
    old.to_parquet(path, index=False)
    calls = []
    class Session:
        def get(self, url, **kw):
            args = kw["params"]
            calls.append(args)
            if kind == "coinbase":
                times = pd.date_range(pd.Timestamp(args["start"]), pd.Timestamp(args["end"]), freq=step, inclusive="left")
                payload = [[int(t.timestamp()), .5, 2, 1, 1.5, 10] for t in times]
            else:
                a = pd.Timestamp(args["startTime"], unit="ms", tz="UTC")
                b = pd.Timestamp(args["endTime"] + 1, unit="ms", tz="UTC")
                times = pd.date_range(a, b, freq=step, inclusive="left")[:1000]
                payload = [[int(t.timestamp() * 1000), 1, 2, .5, 1.5, 10,
                            int((t + step).timestamp() * 1000) - 1, 10, 1, 5, 5, 0] for t in times]
            if partial:
                payload = []
            return SimpleNamespace(json=lambda: payload, raise_for_status=lambda: None)
    run = mod.update_coinbase if kind == "coinbase" else mod.update_spot
    if partial:
        with pytest.raises(RuntimeError, match="Missing closed"):
            run("BTC-USD" if kind == "coinbase" else "BTCUSDT", Session())
    else:
        run("BTC-USD" if kind == "coinbase" else "BTCUSDT", Session())
        repaired = pd.read_parquet(path)
        assert len(repaired) == 1010
        assert repaired.open_time.max() == now - step
        assert len(calls) >= 3
        calls.clear()
        assert run("BTC-USD" if kind == "coinbase" else "BTCUSDT", Session()) == 0
        assert not calls


@pytest.mark.parametrize("kind", ["coinbase", "spot"])
def test_old_coinbase_spot_research_holes_are_preserved(tmp_path, monkeypatch, kind):
    mod = script("coinbase_spot_update")
    monkeypatch.setattr(mod, "CB", tmp_path)
    monkeypatch.setattr(mod, "SP", tmp_path)
    step = pd.Timedelta(hours=1 if kind == "coinbase" else 4)
    now = pd.Timestamp.now(tz="UTC").floor("h" if kind == "coinbase" else "4h")
    times = pd.DatetimeIndex([pd.Timestamp("2020-01-01", tz="UTC")]).append(
        pd.date_range(mod.CHECK_START, now-step, freq=step))
    path = tmp_path / ("BTC-USD_1h.parquet" if kind == "coinbase" else "BTCUSDT_spot_4h.parquet")
    pd.DataFrame({"open_time": times, "open": 1., "high": 2., "low": .5, "close": 1.5, "volume": 10.}).to_parquet(path,index=False)
    run = mod.update_coinbase if kind == "coinbase" else mod.update_spot
    assert run("BTC-USD" if kind == "coinbase" else "BTCUSDT", SimpleNamespace()) == 0
    assert len(pd.read_parquet(path)) == len(times)


# ---------------------------------------------------------------- data completeness check (startup + every cycle)
NOW = "2026-10-02T12:02:00Z"


def complete_inputs(pipe, db, tmp_path, monkeypatch, now=NOW):
    """A DB + plan folder where nothing is missing at `now` (BTCUSDT 4h only)."""
    now_ms = pipe._ms(now)
    step = pipe.H4_MS
    last = now_ms // step * step - step
    first = last - 10 * step
    monkeypatch.setattr(pipe, "SYMS", ["BTCUSDT"])
    monkeypatch.setattr(pipe, "INTERVALS", {"4h": step})
    monkeypatch.setattr(pipe, "ROOT", tmp_path)
    monkeypatch.setattr(pipe, "static_inputs_missing", lambda: [])
    folder = tmp_path / pipe.PLAN_DIR
    folder.mkdir(parents=True, exist_ok=True)
    slot = pipe.due_slot(now_ms)
    with db.write() as c:
        c.executemany("INSERT INTO candles VALUES(?,?,?,?,?,?,?,?)",
                      [("BTCUSDT", "4h", t, 1, 2, .5, 1.5, 10) for t in range(first, last + step, step)])
        c.executemany("INSERT INTO equity(source, t, equity) VALUES(?, 1, 100)", [(f"tm_{p}",) for p in pipe.catalog.PIPELINES])
    db.kv_set("candle_start_BTCUSDT_4h", first)
    for p in pipe.catalog.PIPELINES:
        bar = str(pd.Timestamp(slot, unit="ms", tz="UTC"))
        db.kv_set(f"trade_plan_{p}", {"decision_bar": bar, "coins": {}})
        db.kv_set(f"plan_status_{p}", {"completed_slot": slot})
        db.kv_set(f"summary_tm_{p}", {"monthly_last_year": 1})
        (folder / f"trade_plan_{p}.json").write_text(json.dumps({"decision_bar": bar}))
    mp = pipe.multiphase  # v376: its four clock-shifted sub-plans are complete too
    for s in mp.PHASES:
        db.kv_set(mp.sub_key(s), {"decision_bar": str(pd.Timestamp(mp.phase_due_slot(now_ms, s), unit="ms", tz="UTC")), "coins": {}})
        db.kv_set(f"plan_status_{mp.PIPE}_s{s}", {"completed_slot": mp.phase_due_slot(now_ms, s)})
        (folder / f"{mp.sub_key(s)}.json").write_text("{}")
    return now_ms


def forbid(monkeypatch, pipe):
    history = importlib.import_module("backend.history_tm")

    def boom(*a, **kw):
        raise AssertionError("no repair expected")
    monkeypatch.setattr(pipe, "job_candles", boom)
    monkeypatch.setattr(history, "build", boom)
    return history


def test_check_with_nothing_missing_does_no_work(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch)
    forbid(monkeypatch, pipe)
    for _ in range(2):  # idempotent
        report = pipe.ensure_data(build_summaries=True, now_ms=now_ms)
        assert report["candles"] == [] and report["plans_stale"] == {} and report["summaries_missing"] == []
        assert report["fixed"] == [] and report["errors"] == [] and not report["candles_repaired"]
        assert "nothing missing" in report["message"]
    assert db.kv_get("data_check")["checked_at"] == now_ms


def test_check_finds_candle_gaps_stale_plans_and_missing_replays(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch)
    history = forbid(monkeypatch, pipe)
    step = pipe.H4_MS
    last = now_ms // step * step - step
    with db.write() as c:  # an interior hole and a stale end
        c.execute("DELETE FROM candles WHERE t IN (?, ?)", (last - 5 * step, last))
        c.execute("DELETE FROM equity WHERE source = 'tm_v301'")  # summary present but its replay rows are gone
    db.kv_set("summary_tm_v342", None)
    db.kv_set("trade_plan_v367", {})
    (tmp_path / pipe.PLAN_DIR / "trade_plan_v315.json").unlink()
    repaired, built = [], []
    monkeypatch.setattr(pipe, "job_candles", lambda: repaired.append(1) or "candles upserted: 2")
    monkeypatch.setattr(history, "build", lambda p, db: built.append(p) or f"tm_{p}: rebuilt")
    report = pipe.ensure_data(build_summaries=True, now_ms=now_ms)
    assert any("missing at the end" in x for x in report["candles"]) and any("interior gap" in x for x in report["candles"])
    assert repaired == [1] and report["candles_repaired"]
    assert report["plans_stale"] == {"v367": "no stored plan", "v315": "plan file missing"}
    ranked = pipe.catalog.ranked()
    assert built == sorted(["v301", "v342"], key=ranked.index)  # best first, only the missing ones
    # A failing candle repair is reported as an input error, never raised.
    monkeypatch.setattr(pipe, "job_candles", lambda: (_ for _ in ()).throw(RuntimeError("binance down")))
    report = pipe.ensure_data(now_ms=now_ms)
    assert report["errors"] and "binance down" in report["errors"][0] and not report["candles_repaired"]
    with pytest.raises(RuntimeError, match="binance down"):
        pipe.job_check()


def test_old_plan_decision_bar_is_stale(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch)
    old = str(pd.Timestamp(pipe.due_slot(now_ms) - pipe.H4_MS, unit="ms", tz="UTC"))
    db.kv_set("trade_plan_v340", {"decision_bar": old})
    assert pipe.stale_plans(now_ms) == {"v340": "plan older than the last closed 4h bar"}
    # the next bar makes every plan stale
    assert set(pipe.stale_plans(now_ms + pipe.H4_MS)) == set(pipe.catalog.plan_pipes())


def test_failed_replay_build_is_not_retried_every_refresh(backend, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    history = importlib.import_module("backend.history_tm")
    monkeypatch.setattr(pipe, "missing_summaries", lambda: ["v342"])
    calls = []

    def build(p, db):
        calls.append(p)
        raise RuntimeError("research cache missing")
    monkeypatch.setattr(history, "build", build)
    with pytest.raises(RuntimeError, match="research cache missing"):
        pipe.build_missing_summaries()
    assert "skipped" in pipe.build_missing_summaries() and calls == ["v342"]
    with pytest.raises(RuntimeError):
        pipe.build_missing_summaries(force=True)
    assert calls == ["v342", "v342"]
    monkeypatch.setattr(history, "build", lambda p, db: f"tm_{p}: ok")
    assert pipe.build_missing_summaries(force=True) == "summaries: tm_v342: ok"
    assert db.kv_get(pipe.SUMMARY_FAILURES_KEY) == {}


def test_cycle_checks_first_then_plans_best_first_then_missing_replays(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    history = importlib.import_module("backend.history_tm")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch, now=pd.Timestamp(db.now_ms(), unit="ms", tz="UTC"))
    step = pipe.H4_MS
    with db.write() as c:  # the newest closed candle is not stored yet
        c.execute("DELETE FROM candles WHERE t = ?", (now_ms // step * step - step,))
    db.kv_set("summary_tm_v342", None)  # missing replay
    db.kv_set("summary_tm_v362", {"monthly_last_year": 99, "gate_dd": 10, "win_hidden": .7})  # now the best pipeline
    calls = []
    for attr in ["job_candles", "job_aggflow", "job_backfill", "job_shadow_fast"]:
        monkeypatch.setattr(pipe, attr, lambda attr=attr: calls.append(attr) or "ok")
    slot = db.now_ms() // step * step
    for p in pipe.catalog.PIPELINES:
        (tmp_path / pipe.PLAN_DIR / f"trade_plan_{p}.json").write_text(json.dumps({
            "decision_bar": str(pd.Timestamp(slot, unit="ms", tz="UTC")), "coins": {}, "net_return_pct": 0, "bars": []}))
        db.kv_set(f"plan_status_{p}", None)

    def run(cmd, **kw):
        calls.append(cmd[cmd.index("--candidate") + 1] if "--candidate" in cmd else "scorecard")
        return SimpleNamespace(returncode=0, stderr="", stdout="")
    monkeypatch.setattr(pipe.subprocess, "run", run)
    monkeypatch.setattr(history, "store_paper", lambda *a: None)
    monkeypatch.setattr(pipe.multiphase, "refresh", lambda db_, slot=None: calls.append("v376_R2_4P")
                        or db_.kv_set("plan_status_v376", {"completed_slot": slot, "completed_at": db_.now_ms()}) or "ok")
    monkeypatch.setattr(history, "build", lambda p, db: calls.append("build " + p) or f"tm_{p}: ok")
    msg = pipe.job_cycle()
    candidates = [pipe.catalog.PIPELINES[p]["candidate"] for p in pipe.catalog.plan_pipes()]
    assert candidates[0] == "v362_M4"
    # the check repaired the candle (so the candle step does not fetch again), then the inputs, the plans best first,
    # the missing replay, and the scorecard
    assert calls == ["job_candles", "job_aggflow", "job_backfill", "job_shadow_fast", *candidates, "build v342", "scorecard"]
    assert "data check:" in msg and "repaired by the data check" in msg
    assert db.kv_get("data_check")["summaries_missing"] == ["v342"]


@pytest.mark.parametrize("case", ["stale", "summaries", "clean", "failed"])
def test_startup_check_then_cycle_only_when_needed(backend, monkeypatch, case):
    _, db, _ = backend
    server = importlib.import_module("backend.server")
    events = []
    report = {"plans_stale": {"v321": "no stored plan"} if case == "stale" else {},
              "summaries_missing": ["v342"] if case == "summaries" else []}

    def check():
        events.append("check")
        db.kv_set(server.pipeline.DATA_CHECK_KEY, report)
        if case == "failed":
            raise RuntimeError("candles: binance down")
        return "data check"
    monkeypatch.setattr(server.pipeline, "job_check", check)
    monkeypatch.setattr(server.pipeline, "job_summaries", lambda: events.append("summaries") or "ok")
    monkeypatch.setattr(server, "_run_cycle_until_done", lambda trigger: events.append("cycle " + trigger))
    monkeypatch.setattr(server, "_cycle_incomplete", lambda t: False)
    server._startup_check()
    expected = {"stale": ["check", "cycle startup"], "summaries": ["check", "summaries"], "clean": ["check"],
                "failed": ["check", "cycle startup"]}[case]
    assert events == expected
    job = db.one("SELECT kind, status, triggered_by FROM jobs WHERE kind = 'check'")
    assert job == {"kind": "check", "status": "failed" if case == "failed" else "done", "triggered_by": "startup"}


def test_startup_check_is_skipped_while_another_job_runs(backend, monkeypatch):
    server = importlib.import_module("backend.server")
    events = []
    monkeypatch.setattr(server.pipeline, "job_check", lambda: events.append("check") or "ok")
    monkeypatch.setattr(server, "_run_cycle_until_done", lambda trigger: events.append("cycle " + trigger))
    assert server.pipeline._job_lock.acquire(blocking=False)
    try:
        server._startup_check()
    finally:
        server.pipeline._job_lock.release()
    assert events == ["cycle startup"]  # no concurrent check; the cycle retries until the lock is free


@pytest.mark.parametrize("enabled", [True, False])
def test_server_startup_launches_background_scheduler_only_when_enabled(backend, monkeypatch, enabled):
    from dataclasses import replace
    config, _, _ = backend
    server = importlib.import_module("backend.server")
    monkeypatch.setattr(server, "SETTINGS", replace(config.SETTINGS, scheduler_enabled=enabled))
    started = []

    class Thread:
        def __init__(self, target, name, daemon):
            started.append((target, daemon))

        def start(self):
            started.append("start")
    monkeypatch.setattr(server.threading, "Thread", Thread)
    server._startup()
    assert started == ([(server._scheduler, True), "start"] if enabled else [])


def test_plan_generated_before_a_plan_code_change_is_stale(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch)
    script = tmp_path / "scripts/forward_trade.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("# plan code")
    os.utime(script, (now_ms / 1000, now_ms / 1000))
    before, after = (str(pd.Timestamp(now_ms + d, unit="ms", tz="UTC")) for d in (-60_000, 60_000))
    for p in pipe.catalog.PIPELINES:
        plan = db.kv_get(f"trade_plan_{p}")
        db.kv_set(f"trade_plan_{p}", {**plan, "generated_at": after})
    db.kv_set("trade_plan_v367", {**db.kv_get("trade_plan_v367"), "generated_at": before})
    assert pipe.stale_plans(now_ms) == {"v367": "plan code changed after the plan was generated"}


def test_flow_store_size_check_flags_a_doubled_day(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    now_ms = complete_inputs(pipe, db, tmp_path, monkeypatch)
    monkeypatch.setattr(pipe.db, "now_ms", lambda: now_ms)
    monkeypatch.setattr(pipe, "SYMS", ["BTCUSDT"])
    step = pipe.H4_MS
    last = now_ms // step * step - step
    times = pd.to_datetime([last - k * step for k in range(10, -1, -1)], unit="ms", utc=True)
    flow = pd.DataFrame({"buy_lt10k": 6.25, "sell_lt10k": 6.25, "n_lt10k": 3}, index=times)  # candles: v 10 x mid 1.25 = 12.5
    store = tmp_path / pipe.FLOW_STORES[0]
    store.mkdir(parents=True, exist_ok=True)
    flow.to_parquet(store / "BTCUSDT_flow_4h.parquet")
    assert pipe.flow_volume_issues() == []
    flow.loc[flow.index[-6:], ["buy_lt10k", "sell_lt10k"]] *= 2  # the last day counted twice
    flow.to_parquet(store / "BTCUSDT_flow_4h.parquet")
    issues = pipe.flow_volume_issues()
    assert len(issues) == 1 and "aggflow_20260928_orders/BTCUSDT" in issues[0] and "outside [0.7, 1.3]" in issues[0]


# ---------------------------------------------------------------- v376 R2-4P: multi-phase sub-plans (backend/multiphase.py)
def pipe_ms(x):
    return int(pd.Timestamp(x).timestamp() * 1000)


def _sub_plan(s, now, net=0.0, state="flat"):
    start = pd.Timestamp("2026-10-04T04:00Z") + pd.Timedelta(hours=s)
    bar = (pd.Timestamp(now) - pd.Timedelta(hours=s)).floor("4h") + pd.Timedelta(hours=s)
    coin = {"symbol": "SOLUSDT", "price": 100.0 + s, "target_weight": 0.2, "state": state,
            "dips": [{"rung": 2.5, "buy_limit": 90.0, "size_frac": 0.04, "agent_size": 1.0, "agent_tp": 1.0}]}
    if state == "position":
        coin["position"] = {"side": "LONG", "weight": 0.4, "avg_entry": 95.0, "sl": 90.0, "tp": 110.0}
    if state == "pending":
        coin["order"] = {"kind": "open", "side": "BUY", "price": 97.0, "weight": 0.2}
    return {"freeze": str(start), "decision_bar": str(bar), "next_decision": str(bar + pd.Timedelta(hours=4, minutes=5)),
            "generated_at": str(pd.Timestamp(now)), "net_return_pct": net, "policy": {"name": "x"},
            "coins": {"SOLUSDT": coin}, "events": [{"t": str(start + pd.Timedelta(minutes=30)), "symbol": "SOLUSDT", "kind": "book_fill",
                                                    "side": "buy", "price": 95.0, "weight": 0.4}],
            "equity_curve": [[str(start + pd.Timedelta(hours=4)), 1 + net / 100]], "bars": []}


def test_phase_due_slot_and_next_hourly_run(backend):
    mp = importlib.import_module("backend.multiphase")
    server = importlib.import_module("backend.server")
    assert mp.phase_due_slot(pipe_ms("2026-10-04T05:01:00Z"), 1, 1) == pipe_ms("2026-10-04T05:00:00Z")
    assert mp.phase_due_slot(pipe_ms("2026-10-04T05:00:30Z"), 1, 1) == pipe_ms("2026-10-04T01:00:00Z")  # before minute 1: previous bar
    assert mp.phase_due_slot(pipe_ms("2026-10-04T05:01:00Z"), 0, 1) == pipe_ms("2026-10-04T04:00:00Z")
    assert mp.phase_due_slot(pipe_ms("2026-10-04T05:01:00Z"), 3, 1) == pipe_ms("2026-10-04T03:00:00Z")
    at = lambda x: pd.Timestamp(x).to_pydatetime()  # noqa: E731
    off = server.SETTINGS.schedule_offset_minutes
    assert server._next_phase_run(at("2026-10-04T03:30Z")) == at("2026-10-04T05:00Z") + timedelta(minutes=off)  # hour 4 = the 4h cycle
    assert server._next_phase_run(at("2026-10-04T05:00:00Z")) == at("2026-10-04T05:00Z") + timedelta(minutes=off)
    assert server._next_phase_run(at("2026-10-04T05:00Z") + timedelta(minutes=off)) == at("2026-10-04T06:00Z") + timedelta(minutes=off)


def test_merge_tags_phases_and_scales_to_total_account():
    mp = importlib.import_module("backend.multiphase")
    now = pd.Timestamp("2026-10-05T06:30Z")
    subs = {0: _sub_plan(0, now, 4.0, "position"), 1: _sub_plan(1, now, 0.0, "pending"), 2: _sub_plan(2, now, -2.0), 3: _sub_plan(3, now, 2.0)}
    m = mp.merge(subs, now)
    assert m["multi_phase"] and m["net_return_pct"] == 1.0  # mean of the four sub-books (= the summed sub-accounts)
    caps = {p["phase"]: p["capital"] for p in m["phases"]}
    assert abs(sum(caps.values()) - 1) < 1e-5 and abs(caps[0] - 0.25 * 1.04 / 1.01) < 1e-6
    c = m["coins"]["SOLUSDT"]
    assert c["state"] == "position" and [r["label"] for r in c["subs"]] == ["khung +0h", "khung +1h", "khung +2h", "khung +3h"]
    assert abs(c["subs"][0]["position"]["weight"] - 0.4 * caps[0]) < 1e-6 and c["subs"][0]["position"]["weight_sub"] == 0.4
    assert abs(c["subs"][1]["order"]["weight"] - 0.2 * caps[1]) < 1e-6 and c["order"]["phase"] == 1 and c["position"]["phase"] == 0
    assert [d["phase"] for d in c["dips"]] == [0, 1, 2, 3] and abs(c["dips"][2]["size_frac"] - 0.04 * caps[2]) < 1e-6
    assert [e["phase"] for e in m["events"]] == [0, 1, 2, 3] and all(p["started"] for p in m["phases"])
    assert m["freeze"] == "2026-10-04 04:00:00+00:00" and m["decision_bar"] == "2026-10-05 06:00:00+00:00"
    assert m["next_decision"] == "2026-10-05 07:05:00+00:00"  # the earliest next shifted close (phase 3)
    curve = dict(m["equity_curve"])
    assert curve[str(pd.Timestamp("2026-10-04T11:00Z"))] == 1.01  # every sub-book has a bar by then: the mean
    assert curve[str(pd.Timestamp("2026-10-04T08:00Z"))] == round((1.04 + 3) / 4, 6)  # only phase 0 has a bar; the others still 1


def test_refresh_runs_due_phases_merges_and_marks_complete(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    mp = pipe.multiphase
    monkeypatch.setattr(pipe, "ROOT", tmp_path)
    folder = tmp_path / mp.PLAN_DIR
    folder.mkdir(parents=True)
    clock = {"now": pipe_ms("2026-10-05T06:02Z")}
    monkeypatch.setattr(db, "now_ms", lambda: clock["now"])
    calls = []

    def run(cmd, **kw):
        s = int(cmd[cmd.index("--phase") + 1])
        assert cmd[cmd.index("--candidate") + 1] == "v321_R2" and cmd[1].endswith("forward_trade_phase.py")
        calls.append(s)
        (folder / f"trade_plan_v376_s{s}.json").write_text(json.dumps(_sub_plan(s, pd.Timestamp(clock["now"], unit="ms", tz="UTC"), s)))
        return SimpleNamespace(returncode=0, stderr="", stdout="")
    monkeypatch.setattr(pipe.subprocess, "run", run)
    msg = mp.refresh(db)
    assert calls == [0, 1, 2, 3] and "merged paper" in msg
    merged = db.kv_get("trade_plan_v376")
    assert merged["multi_phase"] and json.loads((folder / "trade_plan_v376.json").read_text())["net_return_pct"] == merged["net_return_pct"]
    assert db.kv_get("plan_status_v376")["completed_slot"] == clock["now"] // pipe.H4_MS * pipe.H4_MS
    assert db.one("SELECT COUNT(*) AS n FROM trades WHERE source = 'paper_v376'")["n"] == 4
    assert mp.stale_reason(db, clock["now"]) is None
    # one hour later the phase-3 bar (07:00) has closed: only phase 3 is due
    calls.clear()
    clock["now"] = pipe_ms("2026-10-05T07:02Z")
    assert mp.due_phases(db) == [3]
    assert mp.stale_reason(db, clock["now"]) == "khung +3h: not completed for its due shifted bar"
    mp.refresh(db)
    assert calls == [3] and mp.due_phases(db) == []
    # the plan code changed after the sub-plans were made: every phase is rebuilt at once, not at its next shifted bar
    calls.clear()
    code_changed = clock["now"] + 1
    monkeypatch.setattr(mp, "code_mtime_ms", lambda: code_changed)
    assert mp.due_phases(db) == [0, 1, 2, 3] and "plan code changed" in mp.stale_reason(db, clock["now"])
    clock["now"] += 2 * 60_000
    mp.refresh(db)
    assert calls == [0, 1, 2, 3] and mp.due_phases(db) == [] and mp.stale_reason(db, clock["now"]) is None
    # a failing phase raises; the merged plan of the stored sub-plans stays, the phase stays due
    calls.clear()
    clock["now"] = pipe_ms("2026-10-05T08:02Z")

    def fail(cmd, **kw):
        calls.append(int(cmd[cmd.index("--phase") + 1]))
        return SimpleNamespace(returncode=1, stderr="binance down", stdout="")
    monkeypatch.setattr(pipe.subprocess, "run", fail)
    with pytest.raises(RuntimeError, match=r"khung \+0h FAILED"):
        mp.refresh(db)
    assert calls == [0] and mp.due_phases(db) == [0] and db.kv_get("trade_plan_v376")["multi_phase"]


def test_job_phase_plans_and_hourly_retry_while_busy(backend, monkeypatch):
    pipe = importlib.import_module("backend.pipeline")
    monkeypatch.setattr(pipe.multiphase, "refresh", lambda db_: "trade_plan_v376: ok")
    assert pipe.job_phase_plans() == "trade_plan_v376: ok"
    server = importlib.import_module("backend.server")
    seen = []
    monkeypatch.setattr(server.pipeline, "run_job",
                        lambda kind, fn, trig: seen.append((kind, trig)) or {"status": "busy" if len(seen) < 3 else "done"})
    monkeypatch.setattr(server.time, "sleep", lambda s: None)
    assert server._run_phase_plans("hourly")["status"] == "done" and seen == [("phase_plans", "hourly")] * 3


def test_scheduler_runs_hourly_phase_job_between_4h_cycles(backend, monkeypatch):
    _, db, _ = backend
    server = importlib.import_module("backend.server")
    clock = freeze(monkeypatch, server, "2026-10-02T00:30:00Z")
    monkeypatch.setattr(db, "now_ms", lambda: int(clock.current.timestamp() * 1000))
    monkeypatch.setattr(server, "_keep_awake", lambda: None)
    monkeypatch.setattr(server, "_cycle_incomplete", lambda t: False)
    monkeypatch.setattr(server, "_startup_check", lambda: None)
    monkeypatch.setattr(server.pipeline, "refresh_candles_quietly", lambda: True)
    events = []
    monkeypatch.setattr(server, "_run_phase_plans", lambda trig: events.append(("phase", clock.current.strftime("%H:%M"))))

    def cycle(trigger):
        events.append(("cycle", clock.current.strftime("%H:%M")))
        raise StopScheduler()
    monkeypatch.setattr(server, "_run_cycle_until_done", cycle)

    def sleep(seconds):
        clock.current += timedelta(seconds=seconds)
    monkeypatch.setattr(server.time, "sleep", sleep)
    with pytest.raises(StopScheduler):
        server._scheduler()
    off = server.SETTINGS.schedule_offset_minutes
    assert events == [("phase", f"01:{off:02d}"), ("phase", f"02:{off:02d}"), ("phase", f"03:{off:02d}"), ("cycle", f"04:{off:02d}")]


def test_v376_summary_from_research_series(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    monkeypatch.setattr(pipe, "ROOT", tmp_path)
    with pytest.raises(RuntimeError, match="v376_mix_series"):
        pipe.multiphase.build_summary(db)
    series = tmp_path / pipe.multiphase.SERIES
    series.parent.mkdir(parents=True)
    order = ["SOLUSDT", "dip", "LONG", 1, 2, 90.0, None, None, 0.08, 0, 3, 91.0, "TP", 0.5, 90.0, 1, "limit"]
    series.write_text(json.dumps({"summary": {"monthly_5y": 4.971, "monthly_dev4": 5.24, "monthly_last_year": 3.902, "gate_dd": 18.76,
                                              "losing_years": 0, "yearly": [["2021-09-24", 26.17, 14.04]], "win_all_hidden": 0.6362},
                                  "equity": [["2021-09-24 04:00:00+00:00", 1.0], ["2021-09-24 08:00:00+00:00", 1.01]],
                                  "orders": {"0": [order], "2": [order]}, "note": "n"}))
    monkeypatch.setattr(pipe, "missing_summaries", lambda: ["v376"])
    assert "tm_v376: 2 bars, 2 orders" in pipe.build_missing_summaries(force=True)
    s = db.kv_get("summary_tm_v376")
    assert s["monthly_last_year"] == 3.902 and s["gate_dd"] == 18.76 and s["losing_years"] == 0
    rows = db.rows("SELECT size, entry_type FROM orders WHERE source = 'tm_v376' ORDER BY entry_type")
    assert [r["entry_type"] for r in rows] == ["limit khung +0h", "limit khung +2h"] and abs(rows[0]["size"] - 0.02) < 1e-12
    assert db.one("SELECT COUNT(*) AS n FROM equity WHERE source = 'tm_v376'")["n"] == 2


def test_cycle_publishes_the_running_step(backend, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    seen = []
    monkeypatch.setattr(pipe, "ensure_data", lambda **kw: {"message": "ok"})
    for name, attr in [("candles", "job_candles"), ("aggflow", "job_aggflow"), ("backfill", "job_backfill"),
                       ("shadow", "job_shadow_fast"), ("trade_plan", "job_trade_plan")]:
        monkeypatch.setattr(pipe, attr, lambda: seen.append(dict(db.kv_get("pipeline_input_check"))) or "ok")
    pipe.job_cycle()
    assert [(r["status"], r["step"], r["step_no"], r["steps"]) for r in seen] == [
        ("running", "candles", 2, 6), ("running", "aggflow", 3, 6), ("running", "backfill", 4, 6),
        ("running", "shadow", 5, 6), ("running", "trade_plan", 6, 6)]
    assert db.kv_get("pipeline_input_check")["status"] == "complete"


def test_runners_down_reports_stale_paper_state(backend, tmp_path, monkeypatch):
    _, db, _ = backend
    pipe = importlib.import_module("backend.pipeline")
    monkeypatch.setattr(pipe, "ROOT", tmp_path)
    now = time.time()
    for name, age_min in [("paper", 1), ("paper_d17bfg2c", 90), ("paper_carry", 100), ("paper_straddle", 45), ("dry", 999)]:
        d = tmp_path / "artifacts/bot" / name
        d.mkdir(parents=True)
        (d / "state.json").write_text("{}")
        os.utime(d / "state.json", (now - age_min * 60, now - age_min * 60))
    down = pipe.runners_down(int(now * 1000))
    assert set(down) == {"paper_d17bfg2c", "paper_straddle"}  # carry is hourly (limit 130 min); "dry" is not a paper runner
    assert 89 < down["paper_d17bfg2c"] < 91


def test_startup_report_lists_missing_repaired_and_catch_up(backend):
    server = importlib.import_module("backend.server")
    pipe = importlib.import_module("backend.pipeline")
    now = pipe_ms("2026-10-11T09:34Z")
    report = {"candles": ["BTCUSDT 4h: 10 closed candle(s) missing at the end"], "candles_repaired": True,
              "plans_stale": {"v376": "not completed for the due 4h bar"}, "runners_down": {"paper_d17bfg2c": 2500.0}}
    lines = server.startup_report(report, pipe_ms("2026-10-09T15:50Z"), now, True)
    text = " | ".join(lines)
    assert lines[0] == server.STARTUP_BEGIN and lines[-1] == server.STARTUP_END
    assert "41.7 h" in text and "11 nen 4h" in text and "da tai bu ngay" in text and "plan: 1 plan cu (v376)" in text
    assert "restart_all.ps1 -Only bots" in text and r".\scripts\restart_all.ps1" in text and "CHAY BU NGAY" in text
    calm = server.startup_report({"candles": [], "plans_stale": {}, "runners_down": {}}, now - 600_000, now, False)
    assert "tat ca plan moi" in " | ".join(calm) and "khong can chay bu" in " | ".join(calm)
