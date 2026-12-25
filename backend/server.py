"""Agentic Alpha Lab web API (FastAPI). Read-only for viewers; pipeline jobs are scheduled or started by the admin.

  .venv/Scripts/python.exe -m uvicorn backend.server:app --host 127.0.0.1 --port 8724
Exposed publicly by the Cloudflare tunnel (api-crypto.nguyenchitrai.id.vn -> http://localhost:8724).
"""

from __future__ import annotations

import gzip
import hashlib
import threading
import time
import warnings
from collections import OrderedDict, defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, ORJSONResponse, Response
import orjson

from . import auth, candidate_view, carry_view, catalog, db, pipeline, price_forecast
from .config import ROOT, SETTINGS, log
from .security import BodyLimitMiddleware

# FastAPI >= 0.13x deprecates ORJSONResponse (kept here for the pre-serialized cache); the warning was logged on every request
warnings.filterwarnings("ignore", message="ORJSONResponse is deprecated")

APP_VERSION = "1.0.0"
_started_at = time.time()
MAX_ROWS = 5000
MAX_CANDLES = 30000
app = FastAPI(title="Agentic Alpha Lab API", version=APP_VERSION, default_response_class=ORJSONResponse,
              docs_url=None, redoc_url=None, openapi_url=None, dependencies=[Depends(auth.require_api_access)])
app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(CORSMiddleware, allow_origins=list(SETTINGS.cors_origins), allow_origin_regex=SETTINGS.cors_origin_regex or None,
                   allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"], max_age=3600)
app.add_middleware(BodyLimitMiddleware)

# ------------------------------------------------------------------ TTL cache of serialized (and pre-gzipped) responses
# Hot reads never touch SQLite or re-serialize: each cache entry keeps the JSON bytes, their gzip and an ETag.
_cache: OrderedDict[str, tuple[float, bytes, bytes, str]] = OrderedDict()
_cache_lock = threading.Lock()


def cached(request: Request, key: str, ttl: float, fn) -> Response:
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            _cache.move_to_end(key)
    if not (hit and hit[0] > now):
        raw = orjson.dumps(fn(), option=orjson.OPT_SERIALIZE_NUMPY)
        hit = (now + ttl, raw, gzip.compress(raw, 5) if len(raw) > 1024 else b"", '"' + hashlib.blake2b(raw, digest_size=12).hexdigest() + '"')
        with _cache_lock:
            _cache[key] = hit
            while len(_cache) > 3000:
                _cache.popitem(last=False)
    headers = {"ETag": hit[3], "Cache-Control": f"private, max-age={int(min(ttl, 30))}", "Vary": "Authorization, Accept-Encoding"}
    if request.headers.get("if-none-match") == hit[3]:
        return Response(status_code=304, headers=headers)
    if hit[2] and "gzip" in request.headers.get("accept-encoding", ""):
        return Response(hit[2], media_type="application/json", headers={**headers, "Content-Encoding": "gzip"})
    return Response(hit[1], media_type="application/json", headers=headers)


def clear_cache():
    with _cache_lock:
        _cache.clear()


# ------------------------------------------------------------------ per-IP rate limit (token bucket)
_buckets: dict[str, list[float]] = defaultdict(lambda: [40.0, time.time()])
_bucket_lock = threading.Lock()


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    import ipaddress
    peer = request.client.host if request.client else "?"
    ip = peer
    if peer in ("127.0.0.1", "::1") and request.headers.get("cf-ray"):
        try:
            ip = str(ipaddress.ip_address(request.headers.get("cf-connecting-ip", "")))
        except ValueError:
            pass
    with _bucket_lock:
        if len(_buckets) > 20000:
            _buckets.clear()
        tokens, last = _buckets[ip]
        now = time.time()
        tokens = min(40.0, tokens + (now - last) * 10.0)  # 10 req/s sustained, bursts of 40
        if tokens < 1:
            _buckets[ip] = [tokens, now]
            return JSONResponse({"detail": "Too many requests."}, status_code=429)
        _buckets[ip] = [tokens - 1, now]
    return await call_next(request)


def _ms_range(start: str | None, end: str | None) -> tuple[int, int]:
    def p(x, default):
        if not x:
            return default
        return int(x) if x.isdigit() else int(datetime.fromisoformat(x.replace("Z", "+00:00")).replace(tzinfo=timezone.utc).timestamp() * 1000)
    try:
        return p(start, 0), p(end, 4102444800000)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(400, "Invalid time range.") from exc


def _check_symbol(symbol: str) -> str:
    s = symbol.upper()
    if s not in pipeline.SYMS:
        raise HTTPException(400, f"symbol must be one of {pipeline.SYMS}")
    return s


# ------------------------------------------------------------------ public
@app.get("/health")
def health():
    heartbeat = _heartbeat["t"]
    last_seen = datetime.fromisoformat(heartbeat).timestamp() if heartbeat else _started_at
    stale = SETTINGS.scheduler_enabled and time.time() - last_seen >= 2400
    return ORJSONResponse({"status": "unhealthy" if stale else "ok"}, status_code=503 if stale else 200,
                         headers={"Cache-Control": "no-store"})


@app.get("/api/status")
def system_status(user: dict = Depends(auth.require_viewer)):
    last = db.one("SELECT kind, status, started_at, finished_at FROM jobs ORDER BY id DESC LIMIT 1")
    cyc = db.one("SELECT status, started_at, finished_at, triggered_by FROM jobs WHERE kind = 'cycle' ORDER BY id DESC LIMIT 1")
    return {"status": "ok", "version": APP_VERSION, "pipeline": pipeline.PIPELINE, "last_job": last, "last_cycle": cyc,
            "scheduler": SETTINGS.scheduler_enabled, "next_cycle_utc": _next_cycle["t"], "scheduler_heartbeat_utc": _heartbeat["t"],
            "last_cycle_done_ms": _last_cycle_ms(), "input_check": db.kv_get("pipeline_input_check"),
            "liquidations": _liquidations_status()}


def _liquidations_status() -> dict:
    try:
        from . import liquidations
        return liquidations.status()
    except Exception as exc:  # status must never break /api/status
        return {"running": False, "error": type(exc).__name__}


@app.get("/api/public/config")
def public_config():
    return {"google_client_id": SETTINGS.google_client_id, "symbols": pipeline.SYMS, "pipeline": pipeline.PIPELINE,
            "automatic_viewer_access": SETTINGS.allow_any_google_viewer, "admin_contact_email": SETTINGS.admin_contact_email}


@app.post("/api/auth/google")
def auth_google(request: Request, payload: dict = Body(...)):
    cred = str(payload.get("credential", ""))
    if not cred or len(cred) > 8192:
        raise HTTPException(400, "credential is required")
    return _session_response(request, auth.login(cred))


@app.get("/api/auth/me")
def auth_me(user: dict | None = Depends(auth.current_user)):
    if user is None:
        raise HTTPException(401, "Sign in with Google.")
    return user


REFRESH_COOKIE = "aal_refresh"


def _trusted_origin(origin: str) -> bool:
    import re
    return origin in SETTINGS.cors_origins or bool(SETTINGS.cors_origin_regex and re.fullmatch(SETTINGS.cors_origin_regex, origin))


def _refresh_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        token = header[7:].strip()  # API clients may send refresh credentials in the header.
    else:
        if not _trusted_origin(request.headers.get("origin", "")):
            raise HTTPException(403, "Trusted Origin is required for cookie authentication.")
        token = request.cookies.get(REFRESH_COOKIE)
    if not isinstance(token, str) or not token or len(token) > 512:
        raise HTTPException(401, "Refresh token is required.")
    return token


def _session_response(request: Request, pair: dict):
    token = pair.pop("refresh_token")
    response = ORJSONResponse(pair, headers={"Cache-Control": "no-store"})
    local = auth.is_local_request(request)
    response.set_cookie(REFRESH_COOKIE, token, httponly=True, secure=not local,
                        samesite="lax" if local else "none", path="/",
                        max_age=max(0, pair["refresh_expires_at"] - int(time.time())))
    return response


@app.post("/api/auth/refresh")
def auth_refresh(request: Request):
    return _session_response(request, auth.refresh_session(_refresh_token(request)))


@app.post("/api/auth/logout")
def auth_logout(request: Request):
    auth.revoke_session(_refresh_token(request))
    response = ORJSONResponse({"ok": True})
    response.delete_cookie(REFRESH_COOKIE, path="/", httponly=True, secure=not auth.is_local_request(request),
                           samesite="lax" if auth.is_local_request(request) else "none")
    return response


@app.middleware("http")
async def auth_no_store(request: Request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/"):
        origin = request.headers.get("origin")
        if origin and not _trusted_origin(origin):
            return JSONResponse({"detail": "Origin is not allowed."}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    if request.url.path.startswith(("/api/auth/", "/api/admin/")):
        response.headers["Cache-Control"] = "no-store"
    return response


# ------------------------------------------------------------------ viewer
@app.get("/api/overview")
def overview(request: Request, pipeline: str | None = None, user: dict = Depends(auth.require_viewer)):
    """pipeline=v205/v233/v236/v240: the walk-forward summary of that executable trade-mode pipeline (history_tm)."""
    pipeline = pipeline or catalog.default_pipeline(user)
    catalog.require_pipeline(user, pipeline)
    if pipeline in catalog.PIPELINES or pipeline in catalog.LEGACY_TM:
        # g2c (deployed BOT "G2 + carry"): own walk-forward summary, the v376 plan file
        return cached(request, f"overview:{pipeline}", 60, lambda: {"walkforward": catalog.walkforward(pipeline),
                                                                   "plan": db.kv_get(catalog.plan_key(pipeline), {}),
                                                                   "plan_source": catalog.plan_source(pipeline)})

    def load():
        latest = db.one("SELECT id, decision_time, created_at, scale, governor, gross, pipeline FROM runs WHERE source = 'live' "
                        "ORDER BY decision_time DESC LIMIT 1")
        books = db.rows("SELECT symbol, side, weight, entry, sl, tp, confidence, strength, members_agree FROM run_books WHERE run_id = ?",
                        (latest["id"],)) if latest else []
        return {"latest": latest, "books": books, "forward": db.kv_get("forward_summary"),
                "walkforward": db.kv_get("walkforward_summary"),
                "last_job": db.one("SELECT kind, status, started_at, finished_at FROM jobs ORDER BY id DESC LIMIT 1")}
    return cached(request, "overview", 20, load)


@app.get("/api/pipelines_summary")
def pipelines_summary(request: Request, user: dict = Depends(auth.require_viewer)):
    """Walk-forward summary of every paper pipeline (history_tm) + its paper result since the freeze, for the pipeline evidence table."""
    settings = catalog.policy()
    order = settings["order"]
    permitted = set(catalog.allowed(user))

    def load():
        out = {}
        try:  # scripts/prospective_scorecard.py output (live paper result vs the walk-forward bootstrap expectation)
            score = {r["pipeline"]: r for r in orjson.loads((ROOT / "artifacts/research/advisor_shadow/prospective_scorecard.json").read_bytes())["rows"]}
        except Exception:  # noqa: BLE001
            score = {}
        for i, p in enumerate(order, 1):
            if p in catalog.BOT and not catalog.bot_access(user):
                continue  # the Bot tab (its evaluation included) is visible only with the account's BOT grant
            # Historical evaluation remains public to approved viewers; never serialize plans/signals here.
            wf = catalog.walkforward(p)
            summary = {k: wf.get(k) for k in catalog.SUMMARY_FIELDS}
            locked = p not in permitted
            # g2c shares the v376 plan file (same live signals); paper result shown from v376's plan.
            plan = (db.kv_get(catalog.plan_key(p), {}) or {}) if not locked else {}
            out[p] = {"rank": i, "locked": locked, "locked_for_viewers": settings["locked"][p],
                      "automatic_order": settings["automatic"], "walkforward": summary, "plan_source": catalog.plan_source(p),
                      "paper_net_pct": plan.get("net_return_pct"), "freeze": plan.get("freeze"),
                      "prospective": None if locked else {k: score.get(p, {}).get(k) for k in ("days", "live_pct", "expected_p50", "percentile")},
                      "admin_contact_email": SETTINGS.admin_contact_email if locked else None}
        return out
    return cached(request, "pipelines_summary:" + user["role"] + ":" + str(settings["revision"]) + ":" + ",".join(order)
                  + ":" + ",".join(sorted(permitted)), 60, load)



@app.get("/api/trade_plan")
def trade_plan(request: Request, pipeline: str | None = None, user: dict = Depends(auth.require_viewer)):
    """What a trader / bot should have on the exchange now (resting orders, positions with SL/TP) + the event log.

    pipeline=v205 (deployed, default), v233 (T3: TradingView indicator features) or v236 (W2: T3 + whale flow); paper comparison."""
    pipeline = pipeline or catalog.default_pipeline(user)
    catalog.require_pipeline(user, pipeline)
    if pipeline not in catalog.PIPELINES and pipeline not in catalog.LEGACY_TM:
        raise HTTPException(400, "Unknown pipeline.")
    key = catalog.plan_key(pipeline)  # g2c (deployed "G2 + carry") reads the v376 plan
    return cached(request, key, 20, lambda: db.kv_get(key, {}))


@app.get("/api/carry")
def carry(request: Request, user: dict = Depends(auth.require_viewer)):
    """Frozen cash-and-carry paper ledger (scripts/carry_paper.py): rule params + sha, open pairs, settled pairs and
    realised P&L, last ledger run time and a stale flag (> 2 h). Read-only; the ledger file is never written here."""
    return cached(request, "carry", 60, lambda: carry_view.get_carry_view())


@app.get("/api/candidate")
def candidate(request: Request, user: dict = Depends(auth.require_viewer)):
    """Leading BOT candidate K12S: realistic Bybit figures, its paper account and the crash network's current size factors. BOT grant only
    (its trend positions are the deployed bot's signals)."""
    if not catalog.bot_access(user):
        raise HTTPException(403, "The Bot tab requires an admin access grant.")
    return cached(request, "candidate", 15, candidate_view.get_candidate_view)


@app.get("/api/forecast")
def forecast(request: Request, user: dict = Depends(auth.require_viewer)):
    """Price ranges 1 / 3 / 7 days ahead for the 5 majors with their measured hit rate (no direction, no orders)."""
    return cached(request, "forecast", 60, price_forecast.view)


@app.get("/api/signals/latest")
def signal_latest(request: Request, source: str = "live", user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    def load():
        r = db.one("SELECT id, source, decision_time, created_at, scale, governor, gross, pipeline FROM runs WHERE source = ? "
                   "ORDER BY decision_time DESC LIMIT 1", (source,))
        if not r:
            return {"run": None, "books": [], "sleeve": []}
        return {"run": r, "books": db.rows("SELECT * FROM run_books WHERE run_id = ?", (r["id"],)),
                "sleeve": db.rows("SELECT symbol, rung, buy_limit, tp, sl, size_frac FROM run_sleeve WHERE run_id = ? ORDER BY symbol, rung", (r["id"],))}
    return cached(request, f"latest:{source}", 20, load)


@app.get("/api/signals")
def signals(request: Request, source: str = "live", symbol: str | None = None, start: str | None = None, end: str | None = None,
            limit: int = Query(200, ge=1, le=MAX_ROWS), user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    a, b = _ms_range(start, end)
    if symbol:
        sym = _check_symbol(symbol)
        key = f"signals:{source}:{sym}:{a}:{b}:{limit}"
        return cached(request, key, 30, lambda: db.rows(
            "SELECT r.id, r.decision_time, r.scale, r.governor, r.gross, k.side, k.weight, k.entry, k.sl, k.tp, k.confidence, k.strength "
            "FROM runs r JOIN run_books k ON k.run_id = r.id AND k.symbol = ? "
            "WHERE r.source = ? AND r.decision_time BETWEEN ? AND ? ORDER BY r.decision_time DESC LIMIT ?", (sym, source, a, b, limit)))
    key = f"signals:{source}:*:{a}:{b}:{limit}"
    return cached(request, key, 30, lambda: db.rows(
        "SELECT id, decision_time, created_at, scale, governor, gross FROM runs WHERE source = ? AND decision_time BETWEEN ? AND ? "
        "ORDER BY decision_time DESC LIMIT ?", (source, a, b, limit)))


@app.get("/api/signals/at")
def signal_at(request: Request, t: str, source: str = "walkforward", user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    """The run in force at time t (latest decision_time <= t)."""
    ts = _ms_range(t, None)[0]
    r = db.one("SELECT id FROM runs WHERE source = ? AND decision_time <= ? ORDER BY decision_time DESC LIMIT 1", (source, ts))
    if not r:
        raise HTTPException(404, "no run before this time")
    return signal_detail(request, r["id"], user)


@app.get("/api/signals/{run_id}")
def signal_detail(request: Request, run_id: int, user: dict = Depends(auth.require_viewer)):
    access = db.one("SELECT pipeline, source FROM runs WHERE id=?", (run_id,))
    if not access:
        raise HTTPException(404, "run not found")
    catalog.require_pipeline(user, access["pipeline"].split("_")[0])
    catalog.require_source(user, access["source"])
    def load():
        r = db.one("SELECT id, source, decision_time, created_at, scale, governor, gross, pipeline FROM runs WHERE id = ?", (run_id,))
        if not r:
            raise HTTPException(404, "run not found")
        return {"run": r, "books": db.rows("SELECT * FROM run_books WHERE run_id = ?", (run_id,)),
                "sleeve": db.rows("SELECT symbol, rung, buy_limit, tp, sl, size_frac FROM run_sleeve WHERE run_id = ? ORDER BY symbol, rung", (run_id,))}
    return cached(request, f"run:{run_id}", 300, load)


@app.get("/api/candles")
def candles(request: Request, symbol: str, interval: str = "4h", start: str | None = None, end: str | None = None,
            limit: int = Query(1500, ge=1, le=MAX_CANDLES), user: dict = Depends(auth.require_viewer)):
    sym = _check_symbol(symbol)
    if interval not in pipeline.INTERVALS:
        raise HTTPException(400, f"interval must be one of {list(pipeline.INTERVALS)}")
    a, b = _ms_range(start, end)
    key = f"candles:{sym}:{interval}:{a}:{b}:{limit}"
    return cached(request, key, 30, lambda: list(reversed(db.rows(
        "SELECT t, o, h, l, c, v FROM candles WHERE symbol = ? AND interval = ? AND t BETWEEN ? AND ? ORDER BY t DESC LIMIT ?",
        (sym, interval, a, b, limit)))))


@app.get("/api/positions")
def positions(request: Request, symbol: str, source: str = "walkforward", start: str | None = None, end: str | None = None,
              limit: int = Query(3000, ge=1, le=MAX_CANDLES), user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    sym = _check_symbol(symbol)
    a, b = _ms_range(start, end)
    key = f"pos:{source}:{sym}:{a}:{b}:{limit}"
    return cached(request, key, 60, lambda: list(reversed(db.rows(
        "SELECT r.decision_time AS t, k.weight, k.side, k.entry, k.sl, k.tp, k.held, k.avg_entry, k.pos_sl, k.pos_tp "
        "FROM runs r JOIN run_books k ON k.run_id = r.id AND k.symbol = ? "
        "WHERE r.source = ? AND r.decision_time BETWEEN ? AND ? ORDER BY r.decision_time DESC LIMIT ?", (sym, source, a, b, limit)))))


@app.get("/api/trades")
def trades(request: Request, symbol: str, source: str = "walkforward", start: str | None = None, end: str | None = None,
           limit: int = Query(2000, ge=1, le=MAX_CANDLES), user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    sym = _check_symbol(symbol)
    a, b = _ms_range(start, end)
    key = f"trades:{source}:{sym}:{a}:{b}:{limit}"
    return cached(request, key, 60, lambda: list(reversed(db.rows(
        "SELECT t, kind, side, price, weight, extra FROM trades WHERE source = ? AND symbol = ? AND t BETWEEN ? AND ? ORDER BY t DESC LIMIT ?",
        (source, sym, a, b, limit)))))


@app.get("/api/orders")
def orders(request: Request, symbol: str | None = None, source: str = "walkforward", kind: str | None = None,
           start: str | None = None, end: str | None = None, limit: int = Query(5000, ge=1, le=MAX_CANDLES),
           user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    """Orders (position episodes / dip bids) with signal time, entry, SL, TP, exit and result, newest first."""
    a, b = _ms_range(start, end)
    where, args = ["source = ?", "entry_t BETWEEN ? AND ?"], [source, a, b]
    if symbol:
        where.append("symbol = ?"); args.append(_check_symbol(symbol))
    if kind in ("book", "dip"):
        where.append("kind = ?"); args.append(kind)
    sql = (f"SELECT id, symbol, kind, side, signal_t, entry_t, entry_px, sl, tp, size, adds, exit_t, exit_px, exit_reason, pnl_pct, "
           f"avg_px, fills, entry_type, confidence, strength, agree "
           f"FROM orders WHERE {' AND '.join(where)} ORDER BY entry_t DESC LIMIT ?")
    return cached(request, f"orders:{source}:{symbol}:{kind}:{a}:{b}:{limit}", 120, lambda: db.rows(sql, tuple(args + [limit])))


@app.get("/api/orders/stats")
def orders_stats(request: Request, source: str = "walkforward", user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    """Order counts, win rate and average result per symbol / kind / exit reason."""
    return cached(request, f"ostats:{source}", 300, lambda: db.rows(
        "SELECT symbol, kind, exit_reason, COUNT(*) AS n, AVG(pnl_pct) AS avg_pnl, AVG(pnl_pct > 0) AS win, AVG(size) AS avg_size, "
        "MIN(entry_t) AS first_t, MAX(entry_t) AS last_t FROM orders WHERE source = ? GROUP BY symbol, kind, exit_reason", (source,)))


@app.get("/api/confidence")
def confidence(request: Request, user: dict = Depends(auth.require_viewer)):
    catalog.require_pipeline(user, "v205")
    """Historical win rate per confidence level (first four walk-forward years vs the hidden year)."""
    return cached(request, "confidence", 300, lambda: db.kv_get("confidence_stats", {}))


@app.get("/api/equity")
def equity(request: Request, source: str = "walkforward", start: str | None = None, end: str | None = None, points: int = Query(1500, ge=10, le=MAX_ROWS),
           user: dict = Depends(auth.require_viewer)):
    catalog.require_source(user, source)
    a, b = _ms_range(start, end)

    def load():
        r = db.rows("SELECT t, equity FROM equity WHERE source = ? AND t BETWEEN ? AND ? ORDER BY t", (source, a, b))
        step = max(1, len(r) // points)
        return r[::step] + ([r[-1]] if r and (len(r) - 1) % step else [])
    return cached(request, f"equity:{source}:{a}:{b}:{points}", 60, load)


# ------------------------------------------------------------------ admin
@app.get("/api/admin/pipelines")
def admin_pipelines(user: dict = Depends(auth.require_admin)):
    return catalog.policy()


@app.post("/api/admin/pipelines")
def admin_set_pipelines(payload: dict = Body(...), user: dict = Depends(auth.require_admin)):
    settings = catalog.save_policy(payload, user["email"])
    clear_cache()
    return settings


@app.post("/api/admin/run")
def admin_run(payload: dict = Body(...), user: dict = Depends(auth.require_admin)):
    kind = payload.get("kind", "cycle")
    fns = {"cycle": pipeline.job_cycle, "phase_plans": pipeline.job_phase_plans, "signal": pipeline.job_signal, "candles": pipeline.job_candles, "trade_plan": pipeline.job_trade_plan, "shadow": pipeline.job_shadow,
           "forward": pipeline.job_forward, "walkforward": pipeline.job_walkforward,
           "walkforward_tm": pipeline.job_walkforward_tm, "check": pipeline.job_check, "summaries": pipeline.job_summaries}
    if not isinstance(kind, str) or kind not in fns:
        raise HTTPException(400, f"kind must be one of {list(fns)}")
    if pipeline._job_lock.locked():  # the scheduler's cycle / 15-min refresh holds the lock: the job would only log "busy"
        raise HTTPException(409, "Another pipeline job is running. Try again in a few minutes.")

    def work():
        pipeline.run_job(kind, fns[kind], triggered_by=user["email"])
        clear_cache()
    threading.Thread(target=work, daemon=True).start()
    return {"started": kind}


@app.get("/api/admin/jobs")
def admin_jobs(limit: int = Query(50, ge=1, le=500), user: dict = Depends(auth.require_admin)):
    return db.rows("SELECT id, kind, status, started_at, finished_at, triggered_by, message FROM jobs ORDER BY id DESC LIMIT ?", (limit,))


@app.get("/api/admin/users")
def admin_users(user: dict = Depends(auth.require_admin)):
    users = db.rows("SELECT email, name, role, approved, access_revoked, first_seen, last_seen FROM users ORDER BY last_seen DESC")
    for row in users:
        row["role"] = auth.role_for(row["email"])
        row["approved"] = row["role"] in ("admin", "viewer")
        row["granted_pipelines"] = catalog.granted(row["email"])
    return users


@app.post("/api/admin/users")
def admin_set_user(payload: dict = Body(...), user: dict = Depends(auth.require_admin)):
    email = str(payload.get("email", "")).lower().strip()
    if not email or len(email) > 254 or email.count("@") != 1 or any(ch.isspace() for ch in email):
        raise HTTPException(400, "A valid email is required")
    grants = payload.get("pipelines")
    if "pipelines" in payload and (not isinstance(grants, list) or any(
            not isinstance(p, str) or p not in catalog.GRANTABLE for p in grants) or len(set(grants)) != len(grants)):
        raise HTTPException(400, "pipelines must contain unique MANUAL pipeline IDs or 'bot'")
    approved = 1 if payload.get("approved", True) else 0
    if not isinstance(payload.get("approved", True), bool):
        raise HTTPException(400, "approved must be a boolean")
    role = "viewer"  # admins are defined only by ADMIN_EMAILS in the local .env
    with db.write() as c:
        update = "DO UPDATE SET approved = excluded.approved, access_revoked = excluded.access_revoked" if "approved" in payload else "DO NOTHING"
        c.execute("INSERT INTO users(email, role, approved, access_revoked, first_seen, last_seen) VALUES(?,?,?,?,?,?) "
                  "ON CONFLICT(email) " + update,
                  (email, role, approved, 1 - approved, db.now_ms(), db.now_ms()))
        if grants is not None:
            c.execute("DELETE FROM user_pipeline_access WHERE email=?", (email,))
            c.executemany("INSERT INTO user_pipeline_access(email,pipeline,granted_by,granted_at) VALUES(?,?,?,?)",
                          [(email, p, user["email"], db.now_ms()) for p in grants])
    clear_cache()
    return {"email": email, "approved": auth.role_for(email) in ("admin", "viewer"),
            "granted_pipelines": catalog.granted(email)}


# ------------------------------------------------------------------ scheduler
_next_cycle: dict = {"t": None}
_heartbeat: dict = {"t": None}  # last time the scheduler loop was alive (the /health watchdog restarts a dead scheduler)


def _keep_awake():
    """Ask Windows not to sleep while the scheduler thread runs (released automatically when the backend exits)."""
    try:
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        log.info("scheduler: keep-awake requested (system sleep blocked while the backend runs)")
    except Exception as exc:  # not Windows / not allowed: the watchdog task still restarts missed cycles
        log.warning("scheduler: keep-awake unavailable: %r", exc)


def _last_cycle_ms() -> int:
    r = db.one("SELECT finished_at FROM jobs WHERE kind = 'cycle' AND status = 'done' ORDER BY id DESC LIMIT 1")
    return int(r["finished_at"]) if r and r.get("finished_at") else 0


RETRY_FIRST_S, RETRY_MAX_S = 60.0, 900.0


def _run_cycle_until_done(trigger: str):
    """Repeat the cycle until it completes, waiting 1, 2, 4 .. 15 min between attempts (a fixed 60 s retry kept a rate-limited
    exchange API rate-limited: 25 failed cycles in a row on 2026-10-09). The hourly multi-phase plans (the deployed BOT) keep
    running during the waits instead of going stale behind a failing cycle."""
    delay = RETRY_FIRST_S
    nph = _next_phase_run(datetime.now(timezone.utc))
    while True:
        _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
        result = pipeline.run_job("cycle", pipeline.job_cycle, trigger)
        clear_cache()
        if result["status"] == "done":
            return
        left = delay
        while left > 0:
            _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
            step = min(left, max(1.0, (nph - datetime.now(timezone.utc)).total_seconds()))
            time.sleep(step)
            left -= step
            if datetime.now(timezone.utc) >= nph:
                _run_phase_plans("retry-gap", patience_s=0.0)
                nph = _next_phase_run(datetime.now(timezone.utc))
        delay = min(2 * delay, RETRY_MAX_S)
        trigger = "retry"


def _due_slot(now_ms: int) -> int:
    return pipeline.due_slot(now_ms)


def _cycle_incomplete(now_ms: int) -> bool:
    slot = _due_slot(now_ms)
    # display aliases (g2c) share their source's plan: only the plans the scheduler builds are checked
    return any((db.kv_get(f"plan_status_{p}", {}) or {}).get("completed_slot", 0) < slot or not db.kv_get(catalog.plan_key(p))
               for p in catalog.PIPELINES if p not in catalog.PLAN_ALIASES)


def _startup_check():
    """Backend start: the data check runs at once (candle gaps repaired, stale plans / missing replays found), then the
    pipeline cycle (best pipeline first) if any plan is stale or the check could not finish; otherwise only the missing
    walk-forward replays are rebuilt. Both go through pipeline.run_job, so they never overlap another job."""
    _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
    last = _last_cycle_ms()
    result = pipeline.run_job("check", pipeline.job_check, "startup")
    clear_cache()
    report = db.kv_get(pipeline.DATA_CHECK_KEY) or {}
    catch_up = result["status"] != "done" or bool(report.get("plans_stale")) or _cycle_incomplete(db.now_ms())
    for line in startup_report(report, last, db.now_ms(), catch_up):
        log.info("%s", line)
    if catch_up:
        _run_cycle_until_done("startup")  # the cycle also builds missing replays, after the plans
    elif report.get("summaries_missing"):
        pipeline.run_job("summaries", pipeline.job_summaries, "startup")
        clear_cache()


STARTUP_BEGIN, STARTUP_END = "=== STARTUP CHECK ===", "=== END STARTUP CHECK ==="


def startup_report(report: dict, last_cycle_ms: int, now_ms: int, catch_up: bool) -> list[str]:
    """Readable block printed right after the backend starts: what was missing, what the check repaired at once and what the
    catch-up cycle still has to rebuild (run_backend.ps1 -Background prints the same block from backend.log)."""
    lines = [STARTUP_BEGIN]
    if last_cycle_ms:
        missed = max(0, (pipeline.due_slot(now_ms) - last_cycle_ms // pipeline.H4_MS * pipeline.H4_MS) // pipeline.H4_MS)
        lines.append(f"tat may / BE nghi: chu ky cuoi xong {(now_ms - last_cycle_ms) / 3_600_000:.1f} h truoc, {missed} nen 4h da dong tu do")
    else:
        lines.append("chua co chu ky nao hoan tat (DB moi)")
    candles = report.get("candles") or []
    if not candles:
        lines.append("nen 5 coin x 4h/1h/1d: du")
    else:
        fixed = "da tai bu ngay" if report.get("candles_repaired") else "CHUA VA DUOC: " + "; ".join(report.get("errors") or [])[:300]
        lines.append(f"nen: {len(candles)} chuoi thieu ({'; '.join(candles[:3])}{' ...' if len(candles) > 3 else ''}) -> {fixed}")
    stale = report.get("plans_stale") or {}
    lines.append(f"plan: {len(stale)} plan cu ({', '.join(stale)})" if stale else "plan: tat ca plan moi")
    if report.get("summaries_missing"):
        lines.append("replay walk-forward thieu: " + ", ".join(report["summaries_missing"]) + " (dung lai sau khi co plan)")
    down = report.get("runners_down") or {}
    if down:
        lines.append(f"bot paper KHONG chay ({len(down)}): " + ", ".join(f"{k} ({v / 60:.1f} h)" for k, v in down.items())
                     + r" -> chay .\scripts\restart_all.ps1 -Only bots (va -Only carry)")
    else:
        lines.append("bot paper: tat ca dang chay")
    for w in (report.get("warnings") or [])[:3]:
        lines.append("canh bao: " + w[:300])
    lines.append("-> CHAY BU NGAY: chu ky day du (nen, dong lenh lon, tinh bu cac nen bi lo, tao plan); tien do = cac dong 'cycle step'"
                 if catch_up else "-> khong can chay bu")
    lines.append(STARTUP_END)
    return lines


def _next_phase_run(now: datetime) -> datetime:
    """Minute `offset` of the next hour whose clock-shifted 4h bar closes off the standard clock (hour % 4 != 0): the multi-phase
    pipelines (v376 R2-4P) plan that phase then; phase 0 (hour % 4 == 0) runs inside the regular 4h cycle."""
    t = now.replace(minute=0, second=0, microsecond=0) + timedelta(minutes=SETTINGS.schedule_offset_minutes)
    while t <= now or t.hour % 4 == 0:
        t += timedelta(hours=1)
    return t


def _run_phase_plans(trigger: str = "hourly", patience_s: float = 900.0) -> dict:
    """The hourly phase-plan job; waits (20 s steps, at most `patience_s`) while another job (e.g. the 15-min refresh) holds the lock.
    A failure is left to the next refresh cycle, whose trade-plan step re-runs every due phase."""
    waited = 0.0
    while True:
        _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
        result = pipeline.run_job("phase_plans", pipeline.job_phase_plans, trigger)
        clear_cache()
        if result["status"] != "busy" or waited >= patience_s:
            return result
        time.sleep(20)
        waited += 20


def _scheduler():
    _keep_awake()
    _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
    startup = True
    while True:
        try:
            # Always inspect/repair inputs immediately at startup, even if completion markers look current.
            if startup:
                _startup_check()
                startup = False
            elif _cycle_incomplete(db.now_ms()):
                _run_cycle_until_done("catch-up")
            now = datetime.now(timezone.utc)
            nxt = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=4 - now.hour % 4, minutes=SETTINGS.schedule_offset_minutes)
            if nxt - now > timedelta(hours=4):
                nxt -= timedelta(hours=4)
            log.info("scheduler: next pipeline cycle at %s UTC (%s local); candles refresh every 15 min",
                     nxt.strftime("%Y-%m-%d %H:%M"), nxt.astimezone().strftime("%H:%M"))
            _next_cycle["t"] = nxt.isoformat()
            nph = _next_phase_run(datetime.now(timezone.utc))  # hourly multi-phase plans (v376), between the 4h cycles
            while (wait := (nxt - datetime.now(timezone.utc)).total_seconds()) > 0:
                _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
                time.sleep(max(1.0, min(wait, 900, (nph - datetime.now(timezone.utc)).total_seconds())))
                _heartbeat["t"] = datetime.now(timezone.utc).isoformat()
                # A sleep/resume or long refresh may cross several closes. Repair now, without waiting for the next one.
                if _due_slot(db.now_ms()) >= pipeline._ms(nxt) // pipeline.H4_MS * pipeline.H4_MS:
                    break
                if datetime.now(timezone.utc) >= nph:
                    _run_phase_plans("hourly")
                    nph = _next_phase_run(datetime.now(timezone.utc))
                    continue
                if (nxt - datetime.now(timezone.utc)).total_seconds() > 60:
                    if not pipeline.refresh_candles_quietly():
                        _run_cycle_until_done("refresh-retry")
                    clear_cache()
            _run_cycle_until_done("scheduler")
            clear_cache()
            db.optimize()
        except Exception:  # never let one error kill the scheduler thread silently
            log.exception("scheduler: loop error - retrying in 60 s")
            time.sleep(60)


@app.on_event("startup")
def _startup():
    db.init()
    log.info("backend up on http://%s:%s (db %s); scheduler %s", SETTINGS.host, SETTINGS.port, SETTINGS.db_path,
             "ON" if SETTINGS.scheduler_enabled else "OFF")
    if SETTINGS.scheduler_enabled:
        threading.Thread(target=_scheduler, name="pipeline-scheduler", daemon=True).start()
    try:  # optional data recorder: any failure is logged and never affects the API
        from . import liquidations
        liquidations.start_background(SETTINGS.liquidations_enabled, book=SETTINGS.topbook_enabled)
    except Exception:
        log.exception("liquidations: collector not started")


@app.on_event("shutdown")
def _shutdown():
    try:
        from . import liquidations
        liquidations.stop_background()
    except Exception:
        log.exception("liquidations: collector stop failed")
