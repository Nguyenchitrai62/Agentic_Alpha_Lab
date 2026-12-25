"""Read-only view of the leading BOT candidate K12S (paper runner artifacts/bot/paper_k12s): realistic Bybit figures, the paper account and
the crash network's current size factors. Never writes, never touches the network, never places orders."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

# research/diagnostics/fullstack (means of two trainings of the crash network, Bybit candles, bot delay, slipping stops, carry f 0.25);
# new75 = 2026-10-09 .. 12-22 without carry (research/diagnostics/rawnets/PLAN.md). %/month, new75 and dd in %.
FIGURES = (
    {"name": "K12S", "note": "đang chạy bot giấy; rủi ro thấp nhất", "years": [1.9, 2.6, 4.1, 8.8, 3.9], "five": 4.2, "dd": 15.0, "new75": -2.9},
    {"name": "G2S", "note": "như K12S nhưng cỡ bắt đáy lớn hơn; lãi cao hơn", "years": [2.1, 2.7, 4.3, 10.6, 4.0], "five": 4.7, "dd": 17.7, "new75": -9.2},
    {"name": "G2+carry", "note": "bản đang triển khai, chưa có mạng CRASH", "years": [1.9, 1.8, 3.9, 10.0, 3.9], "five": 4.2, "dd": 21.4, "new75": -10.9},
)
YEARS = ("2021", "2022", "2023", "2024", "2025")
FEED_STALE_S, BOT_STALE_S = 180, 300


def paths() -> dict:
    from .config import ROOT

    return {"bot": ROOT / "artifacts/bot/paper_k12s", "feed": ROOT / "artifacts/research/crash_shadow/crash_live.json",
            "score": ROOT / "artifacts/research/advisor_shadow/prospective_g2.json"}


def _read(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _num(x):
    try:
        x = float(x)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None


def _paper(folder: Path, now: datetime) -> dict | None:
    ex, st = _read(folder / "exchange.json"), _read(folder / "state.json")
    start, cash = _num(ex.get("equity0")), _num(ex.get("cash"))
    if start is None or cash is None:
        return None
    last, rows, open_pnl = ex.get("last_close") or {}, [], 0.0
    for p in (st.get("ledger") or {}).values():
        qty, entry, side = _num(p.get("qty")), _num(p.get("entry_px")), _num(p.get("side")) or 1.0
        price = _num(last.get(p.get("symbol")))
        if not qty or entry is None:
            continue
        pnl = None if price is None else (price - entry) * qty * (1 if side > 0 else -1)
        open_pnl += pnl or 0.0
        rows.append({"symbol": p.get("symbol"), "kind": "dip" if p.get("kind") == "dip" else "trend", "side": "short" if side < 0 else "long",
                     "qty": qty, "entry": entry, "price": price, "pnl": None if pnl is None else round(pnl, 2)})
    upd = datetime.fromtimestamp((folder / "exchange.json").stat().st_mtime, timezone.utc)
    return {"start": start, "equity": round(cash + open_pnl, 2), "pnl": round(cash + open_pnl - start, 2), "n_open": len(rows),
            "positions": rows, "resting_orders": len(ex.get("orders") or {}),
            "updated_at": upd.isoformat(), "stale": (now - upd).total_seconds() > BOT_STALE_S}


def _feed(path: Path, now: datetime) -> dict | None:
    d = _read(path)
    try:
        asof = datetime.fromisoformat(d["asof"])
        n = Counter(float(r["mult"]) for r in d["rows"])
    except (KeyError, TypeError, ValueError):
        return None
    return {"asof": asof.isoformat(), "half": n.get(0.5, 0), "normal": n.get(1.0, 0), "raised": n.get(1.5, 0),
            "stale": (now - asof).total_seconds() > FEED_STALE_S}


def get_candidate_view(now: datetime | None = None) -> dict:
    now, p = now or datetime.now(timezone.utc), paths()
    s = _read(p["score"])
    rows = s.get("rows") or {}
    score = {k: {"total_pct": _num(rows[k].get("total_pct")), "dd_pct": _num(rows[k].get("dd_pct"))} for k in ("K12S", "G2S", "G2") if isinstance(rows.get(k), dict)}
    return {"figures": list(FIGURES), "years": list(YEARS), "paper": _paper(p["bot"], now), "crash": _feed(p["feed"], now),
            "score": {"start": s.get("start"), "end": s.get("end"), "days": _num(s.get("days")), "rows": score} if score else None}
