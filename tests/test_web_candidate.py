"""GET /api/candidate: the K12S panel of the Bot tab (temporary files only, no network)."""
import json
from datetime import datetime, timedelta, timezone

from tests.test_web_g2carry import _bearer, backend, web_client  # noqa: F401  (fixtures)

NOW = datetime(2026, 12, 25, 4, 0, tzinfo=timezone.utc)


def _files(folder, asof=NOW):
    bot = folder / "bot"
    bot.mkdir(exist_ok=True)
    (bot / "exchange.json").write_text(json.dumps(dict(cash=4990.0, equity0=5000.0, orders={"a": {}, "b": {}}, last_close=dict(ETHUSDT=1500.0, SOLUSDT=60.0))))
    (bot / "state.json").write_text(json.dumps(dict(ledger=dict(
        x=dict(symbol="ETHUSDT", kind="book", side=-1, qty=0.1, entry_px=1550.0), y=dict(symbol="SOLUSDT", kind="dip", side=1, qty=2, entry_px=61.0),
        z=dict(symbol="BNBUSDT", kind="dip", side=1, qty=0, entry_px=5.0)))))
    (folder / "feed.json").write_text(json.dumps(dict(asof=asof.isoformat(), rows=[dict(mult=1.5), dict(mult=1.5), dict(mult=1.0), dict(mult=0.5)])))
    (folder / "score.json").write_text(json.dumps(dict(days=1.0, rows=dict(K12S=dict(total_pct=-0.01, dd_pct=0.2)))))
    return {"bot": bot, "feed": folder / "feed.json", "score": folder / "score.json"}


def test_view_marks_positions_and_stale_feeds(web_client, tmp_path, monkeypatch):  # noqa: F811
    import backend.candidate_view as cv
    monkeypatch.setattr(cv, "paths", lambda: _files(tmp_path))
    v = cv.get_candidate_view(NOW)
    p = v["paper"]
    assert [q["pnl"] for q in p["positions"]] == [5.0, -2.0] and [q["side"] for q in p["positions"]] == ["short", "long"]
    assert p["equity"] == 4993.0 and p["pnl"] == -7.0 and p["resting_orders"] == 2
    assert (v["crash"]["raised"], v["crash"]["normal"], v["crash"]["half"], v["crash"]["stale"]) == (2, 1, 1, False)
    monkeypatch.setattr(cv, "paths", lambda: _files(tmp_path, NOW - timedelta(minutes=10)))
    assert cv.get_candidate_view(NOW)["crash"]["stale"] is True
    monkeypatch.setattr(cv, "paths", lambda: {k: tmp_path / "none" for k in ("bot", "feed", "score")})
    v = cv.get_candidate_view(NOW)
    assert v["paper"] is None and v["crash"] is None and v["score"] is None and v["figures"][0]["name"] == "K12S"


def test_only_accounts_with_the_bot_grant_may_read_it(web_client):  # noqa: F811
    client, _, (_, _, auth, _, _) = web_client
    assert client.get("/api/candidate").status_code in (401, 403)
    assert client.get("/api/candidate", headers=_bearer(auth, "viewer@example.com")).status_code == 403
    assert client.get("/api/candidate", headers=_bearer(auth, "admin@example.com")).status_code == 200
