"""Frozen-model member rows AS OF every 4h bar of the window (ADVISOR_ASOF). Writes ONLY members_<cand>_<k>.jsonl in this folder.
  member_replay.py update <cand>            refresh the append-only input stores once (run alone)
  member_replay.py run <cand> <k> <n>       every n-th bar starting at k; stores are not touched, so workers can run in parallel"""
try:
    import torch  # noqa: F401  (load before pandas on this host)
except ImportError:  # a server without torch: only the DLL load order on the research PC needs it
    pass
import importlib.util, json, os, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]; HERE = Path(__file__).parent
MOD = {"v240_O1": "v240_advisor", "v285_CB": "v285_cb_advisor"}
A, B = pd.Timestamp("2026-09-29 20:00", tz="UTC"), pd.Timestamp("2026-12-23 04:00", tz="UTC")  # bar closes


def load(p):
    s = importlib.util.spec_from_file_location(p, ROOT / f"scripts/{p}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def cache_market(m):
    """Closed klines and funding never change: load each series once, then serve the exact [start, end] slice the advisor asks for."""
    import agentic_alpha_lab.data.binance_usdm as bu
    import requests
    raw, kc, fc = bu.fetch_klines, {}, {}
    lo = {"4h": 520, "1d": 830, "1h": 200}

    def klines(symbol, interval, start, end=None, session=None):
        k = (symbol, interval)
        if k not in kc:
            kc[k] = raw(symbol, interval, (A - pd.Timedelta(days=lo[interval])).to_pydatetime(), B.to_pydatetime(), session=session)
        d, ms = kc[k], lambda x: pd.Timestamp(bu._to_utc_ms(x), unit="ms", tz="UTC")
        assert d.open_time.min() <= ms(start) + pd.Timedelta(days=1), (k, start)
        return d[(d.open_time >= ms(start)) & (d.open_time <= ms(end))].reset_index(drop=True)

    def funding(session, sym):
        t = pd.Timestamp(os.environ["ADVISOR_ASOF"])
        if sym not in fc:
            rows, end = [], int(B.value // 1_000_000)
            for _ in range(3):  # 3000 settlements back from the window end
                j = requests.get(f"{bu.BASE_URL}/fapi/v1/fundingRate", params={"symbol": sym, "limit": 1000, "endTime": end}, timeout=60).json()
                rows = j + rows; end = j[0]["fundingTime"] - 1
            f = pd.DataFrame(rows).drop_duplicates("fundingTime").sort_values("fundingTime")
            f["fundingRate"] = f["fundingRate"].astype(float); f["fundingTime"] = pd.to_datetime(f["fundingTime"], unit="ms", utc=True)
            fc[sym] = f.reset_index(drop=True)
        f = fc[sym]
        return f[f.fundingTime <= t].tail(1000).reset_index(drop=True)

    bu.fetch_klines = klines
    seen, todo = set(), [m]
    while todo:  # every advisor module reachable from the member shares the cached loaders
        x = todo.pop()
        if id(x) in seen: continue
        seen.add(id(x))
        if hasattr(x, "funding_asof"): x.funding_asof = funding
        if getattr(x, "fetch_klines", None) is raw: x.fetch_klines = klines
        todo += [v for v in vars(x).values() if type(v).__name__ == "module" and str(ROOT).lower() in str(getattr(v, "__file__", "")).lower() and ".venv" not in str(v.__file__)]


def main():
    os.chdir(ROOT); what, cand = sys.argv[1], sys.argv[2]
    m = load(MOD[cand])
    closes = pd.date_range(A, B, freq="4h") - pd.Timedelta(milliseconds=1)
    if what == "update":
        os.environ["ADVISOR_ASOF"] = str(closes[-1]); t = time.time(); r = m.advise()
        print("updated + one row", r["decision_bar_close"], r["perp_weight"], f"{time.time() - t:.1f}s"); return
    if cand == "v285_CB":  # advise() loads v154 anew each call: keep one instance and skip the store update
        v154 = m._load("v154_for_v285", ROOT / "scripts/v154_advisor.py"); v154.cbu.update = lambda *a, **k: 0
        m._load = lambda n, p: v154
    else:
        m.v233a.upd.update = lambda *a, **k: 0
    cache_market(v154 if cand == "v285_CB" else m)
    k, n = int(sys.argv[3]), int(sys.argv[4]); out = HERE / f"members_{cand}_{k}.jsonl"
    done = {json.loads(x)["decision_bar_close"] for x in out.read_text().splitlines()} if out.exists() else set()
    for t in closes[k::n]:
        if str(t) in done:
            continue
        os.environ["ADVISOR_ASOF"] = str(t); t0 = time.time()
        for a in range(4):
            try:
                r = m.advise(); break
            except Exception as e:  # noqa: BLE001  (network hiccup: retry, then fail loudly)
                if a == 3: raise
                print("retry", t, repr(e)[:150], flush=True); time.sleep(15 * (a + 1))
        assert pd.Timestamp(r["decision_bar_close"]) == t, (r["decision_bar_close"], t)
        r["decision_bar_close"] = str(t)
        with out.open("a") as f: f.write(json.dumps(r, default=str) + "\n")
        print(cand, t, f"{time.time() - t0:.1f}s", flush=True)


main()
