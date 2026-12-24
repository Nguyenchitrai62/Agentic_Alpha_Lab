import importlib.util
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from bot import atomic

ROOT = Path(__file__).resolve().parents[1]


def test_power_cut_during_the_write_keeps_the_old_file(tmp_path, monkeypatch):
    p = tmp_path / "state.json"
    atomic.write_atomic(p, json.dumps({"v": 1}))

    def cut(fd):
        raise SystemExit("power cut")
    monkeypatch.setattr(os, "fsync", cut)
    with pytest.raises(SystemExit):
        atomic.write_atomic(p, json.dumps({"v": 2}))
    assert json.loads(p.read_text()) == {"v": 1}


def test_write_wins_while_another_process_reads(tmp_path):
    p = tmp_path / "state.json"
    atomic.write_atomic(p, "1")
    f = open(p)
    t = threading.Thread(target=lambda: (time.sleep(0.2), f.close()))
    t.start()
    atomic.write_atomic(p, "2")
    t.join()
    assert p.read_text() == "2" and not (tmp_path / "state.json.tmp").exists()


def test_heartbeat_written_just_after_now_is_fresh(tmp_path):
    s = importlib.util.spec_from_file_location("bh_race", ROOT / "scripts/bot_health.py")
    bh = importlib.util.module_from_spec(s)
    s.loader.exec_module(bh)
    (tmp_path / "actions.jsonl").write_text(json.dumps({"t": "2020-01-01 00:00:00+00:00", "op": "place"}) + "\n")
    (tmp_path / "state.json").write_text("{}")
    now = datetime.now(timezone.utc)
    assert bh.check_dir(tmp_path, None, now - timedelta(seconds=3), 20.0)["cycle_age_s"] < 5
    assert bh.check_dir(tmp_path, None, now + timedelta(minutes=43), 20.0)["cycle_age_s"] > 2500
