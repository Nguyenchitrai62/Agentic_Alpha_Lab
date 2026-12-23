"""Paper evidence restarts after an outage; the go / stop thresholds of 2026-12-24 are read from that restart."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    s = importlib.util.spec_from_file_location("gap_" + name, ROOT / f"scripts/{name}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


T0 = datetime(2026, 10, 1, tzinfo=timezone.utc)
HOURLY = [(T0 + timedelta(hours=h), 5000 + h) for h in range(240)]
LATE = [(T0 + timedelta(days=84, hours=h), 4000 + h) for h in range(48)]


def test_only_a_long_hole_restarts_the_clock():
    g = _load("paper_gap").after_outage
    assert g(HOURLY) == HOURLY
    assert g(HOURLY + LATE) == LATE
    assert g([p for i, p in enumerate(HOURLY) if not 50 < i < 80]) == [p for i, p in enumerate(HOURLY) if not 50 < i < 80]  # 30 h restart
    weekly = [(T0 + timedelta(days=7 * k), 5000) for k in range(6)]
    assert g(weekly) == weekly and g([]) == []


def test_stop_rules_do_not_count_the_outage_as_evidence(tmp_path):
    d = tmp_path / "artifacts/bot/paper_d17bfg2"
    d.mkdir(parents=True)
    (d / "state.json").write_text("{}")
    (d / "actions.jsonl").write_text("")
    (d / "exchange.json").write_text(json.dumps({"equity0": 5000, "equity_curve": [[t.isoformat(), v] for t, v in HOURLY + LATE]}))
    sr = _load("stop_rules")
    r = sr.summarize_runner(tmp_path, "paper_d17bfg2")
    assert r["days"] < 2.1 and not r["golive"]
    assert any("tinh lai tu 2026-12-24" in x for x in r["lines"])
    assert r["dd"] > 0.2  # the loss itself is never hidden
    w = _load("weekly_report").summarize_runner(tmp_path, "paper_d17bfg2", LATE[-1][0])
    assert w["days"] < 2.1 and w["decision"].startswith("CHUA DEN MOC")


def test_decision_thresholds():
    f = _load("weekly_report").decision_text
    assert f(90, -30).startswith("CHUA DEN MOC")
    assert f(91, -7.0).startswith("DUNG") and f(120, 12.0).startswith("DI TIEP") and f(120, 0).startswith("TIEP TUC")
    assert f(182, -3.5).startswith("DUNG") and f(182, 12.0).startswith("TIEP TUC") and f(200, 17.5).startswith("DI TIEP")
    assert f(None, None).startswith("n/a")
