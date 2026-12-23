"""Paper evidence restarts after an outage; the go / stop thresholds of 2026-12-24 are read from that restart."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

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
    assert w["days"] < 2.1


def test_verdict_comes_from_the_continuous_score_not_from_uptime(tmp_path):
    wr = _load("weekly_report")
    assert "chua co" in wr.prospective_lines(tmp_path)[0]
    p = tmp_path / wr.PROSPECTIVE_REL
    p.parent.mkdir(parents=True)
    row = dict(total_pct=13.0, dd_pct=6.0)
    p.write_text(json.dumps(dict(start="2026-12-24 00:00:00+00:00", end="2027-03-26 00:00:00+00:00", days=92.0, rows=dict(G2=row, BOOK=row, DIP=row))))
    L = wr.prospective_lines(tmp_path, datetime(2027, 3, 30, tzinfo=timezone.utc))
    assert "DI TIEP" in L[0] and "13.00%" in L[1] and "CU:" in L[-1]


def test_prospective_books_refuse_missing_rows(monkeypatch):
    import pandas as pd
    import pytest
    pg = _load("prospective_g2")
    a, z = pd.Timestamp("2026-12-24", tz="UTC"), pd.Timestamp("2026-12-26", tz="UTC")
    f = pd.DataFrame(0.1, index=pd.date_range(pd.Timestamp("2026-12-01", tz="UTC"), z, freq="4h"), columns=["BTCUSDT"]).drop(pd.Timestamp("2026-12-25 04:00", tz="UTC"))
    monkeypatch.setattr(pg, "_load", lambda *_: type("F", (), {"live_books": staticmethod(lambda c: f)}))
    with pytest.raises(RuntimeError, match="1 member rows missing"):
        pg.books(z, a)


def test_decision_thresholds():
    f = _load("weekly_report").decision_text
    assert f(90, -30).startswith("CHUA DEN MOC")
    assert f(91, -7.0).startswith("DUNG") and f(120, 12.0).startswith("DI TIEP") and f(120, 0).startswith("TIEP TUC")
    assert f(182, -3.5).startswith("DUNG") and f(182, 12.0).startswith("TIEP TUC") and f(200, 17.5).startswith("DI TIEP")
    assert f(None, None).startswith("n/a")


def test_scorer_refuses_candles_with_a_hole(tmp_path, monkeypatch):
    s = importlib.util.spec_from_file_location("pg_hole", ROOT / "scripts/prospective_g2.py")
    pg = importlib.util.module_from_spec(s)
    s.loader.exec_module(pg)
    monkeypatch.setattr(pg, "CACHE", tmp_path / "a")
    monkeypatch.setattr(pg, "OLDER", tmp_path / "b")
    t0, t1 = pd.Timestamp("2026-12-01", tz="UTC"), pd.Timestamp("2026-12-03", tz="UTC")
    full = pd.DataFrame({"open_time": pd.date_range(t0, t1, freq="1min", inclusive="left"), "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0})
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    f = tmp_path / "a/X_1m.parquet"
    full.iloc[600:].to_parquet(f)  # the warm-up is missing
    with pytest.raises(RuntimeError, match="missing"):
        pg.candles("X", t0, t1)
    full.iloc[:700].to_parquet(tmp_path / "b/X_1m.parquet")  # overlapping older part completes it
    assert len(pg.candles("X", t0, t1)) == len(full)
    full.iloc[600:-300].to_parquet(f)  # stale end
    with pytest.raises(RuntimeError, match="missing"):
        pg.candles("X", t0, t1)
    full.drop(range(1000, 1200)).to_parquet(f)  # hole in the middle
    with pytest.raises(RuntimeError, match="missing"):
        pg.candles("X", t0, t1)
