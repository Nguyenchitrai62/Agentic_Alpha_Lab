"""Test 2 of PLAN.md. dip_breadth.py fetch | run"""
import hashlib, io, json, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd, requests

HERE = Path(__file__).parent; ROOT = HERE.parents[2]
OUT = ROOT / "data/raw/alts_1m_oos_20261224"
OLD = [ROOT / "data/raw/alts_intraday_20260926", ROOT / "data/raw/alts2020_intraday_20260930"]
MAJ = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
V = "https://data.binance.vision/data/futures/um"
A, B = pd.Timestamp("2026-09-24", tz="UTC"), pd.Timestamp("2026-12-23", tz="UTC")
COL = ["open_time", "open", "high", "low", "close"]
RUNGS = (2.5, 3.0, 3.5, 4.0, 5.0); H4 = pd.Timedelta(hours=4)


def get(u):
    for i in range(4):
        try:
            r = requests.get(u, timeout=90)
            if r.status_code == 404: return None
            r.raise_for_status(); c = requests.get(u + ".CHECKSUM", timeout=60); c.raise_for_status()
            if hashlib.sha256(r.content).hexdigest() != c.text.split()[0].lower(): raise RuntimeError("checksum " + u)
            with zipfile.ZipFile(io.BytesIO(r.content)) as z: raw = z.read(z.namelist()[0])
            d = pd.read_csv(io.BytesIO(raw), header=None, skiprows=1 if raw[:4] == b"open" else 0, usecols=range(5)); d.columns = COL
            d["open_time"] = pd.to_datetime(d["open_time"], unit="ms", utc=True); return d
        except requests.RequestException as e: err = e
    raise err


def fetch(sym):
    p = OUT / f"{sym}.parquet"
    if p.exists(): return sym, "cached"
    urls = [f"{V}/monthly/klines/{sym}/1m/{sym}-1m-{m}.zip" for m in ("2026-09", "2026-10", "2026-11")]
    urls += [f"{V}/daily/klines/{sym}/1m/{sym}-1m-2026-12-{d:02d}.zip" for d in range(1, 23)]
    fr = []
    for u in urls:
        d = get(u)
        if d is None: return sym, "missing " + u.rsplit("/", 1)[-1]
        fr.append(d)
    k = pd.concat(fr).drop_duplicates("open_time").sort_values("open_time"); k = k[(k.open_time >= A) & (k.open_time < B)]
    k.to_parquet(p, index=False); return sym, f"ok {len(k)}"


def syms():
    return sorted({re.match(r"([0-9A-Z]+)_1m", f.name).group(1) for d in OLD for f in d.glob("*_1m_20*.parquet")})


def minutes(sym):
    if sym in MAJ:
        d = ROOT / "data/raw" / ("btc_intraday_20260924" if sym == "BTCUSDT" else "majors_intraday_20260924")
        old = [d / (f"klines_1m_{y}.parquet" if sym == "BTCUSDT" else f"{sym}_1m_{y}.parquet") for y in (2025, 2026)]
        new = ROOT / f"data/raw/majors_1m_oos_20261224/{sym}_1m_oos.parquet"
    else:
        old = [d / f"{sym}_1m_{y}.parquet" for d in OLD for y in (2025, 2026)]; new = OUT / f"{sym}.parquet"
    k = pd.concat([pd.read_parquet(f, columns=COL) for f in old + [new] if f.exists()]); k["open_time"] = pd.to_datetime(k["open_time"], utc=True)
    k = k[k.open_time >= pd.Timestamp("2025-07-01", tz="UTC")].drop_duplicates("open_time").set_index("open_time").sort_index()
    g = pd.date_range(k.index[0].floor("D"), B, freq="1min", inclusive="left"); return k.reindex(g).astype(float)


def one(sym):
    k = minutes(sym); rows = []
    for s in range(4):
        x = k.iloc[s * 60:]; n = len(x) // 240
        O, H, L = (x[c].to_numpy()[:n * 240].reshape(n, 240) for c in ("open", "high", "low")); T = x.index[:n * 240:240]
        o = O[:, 0]; sig = pd.Series(o).pct_change(fill_method=None).rolling(360, min_periods=300).std().to_numpy()  # returns up to open(T): known at T
        nx = np.full(n, np.nan); nx[:-1] = o[1:]; xr = np.full(n, np.nan); xr[:-1] = (H[1:, 0] - L[1:, 0]) / o[1:]
        for r in RUNGS:
            lim = o * (1 - r * sig); hit = L[:, 5:239] < lim[:, None]; f = hit.any(1) & np.isfinite(nx) & np.isfinite(lim)
            for i in np.flatnonzero(f):
                m = 5 + int(hit[i].argmax()); tp = lim[i] * (1 + sig[i]); later = H[i, m + 1:] > tp
                fund = 0.0001 if (T[i] + H4).hour % 8 < 4 and ((T[i] + H4).floor("8h") > T[i] + pd.Timedelta(minutes=m)) else 0.0
                if later.any():
                    e = pd.Timedelta(minutes=m + 1 + int(later.argmax())); fd = 0.0001 if (T[i] + e).floor("8h") > T[i] + pd.Timedelta(minutes=m) else 0.0
                    ret, kind = tp / lim[i] * (1 - 0.0002) - 1 - 0.0002 - fd, "tp"
                else:
                    ret, kind = nx[i] * (1 - max(0.0002, 0.25 * xr[i])) / lim[i] * (1 - 0.00055) - 1 - 0.0002 - fund, "time"
                rows.append((sym, s, T[i], r, ret, kind))
    return rows


def stat(d):
    if d.empty: return {}
    day = d.groupby(d["T"].dt.floor("D"))["ret"].agg(["sum", "count"]); m = d.ret.mean(); u = day["sum"] - m * day["count"]
    se = np.sqrt((u ** 2).sum()) / day["count"].sum()
    return dict(fills=len(d), coins=d.sym.nunique(), days=len(day), mean_bps=round(1e4 * m, 1), t_day=round(m / se, 2), win=round(100 * (d.ret > 0).mean(), 1),
                tp=round(100 * (d.kind == "tp").mean(), 1), pos_days=round(100 * (day["sum"] > 0).mean(), 1), worst_day_share_bps=round(1e4 * day["sum"].min() / len(d), 1))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        OUT.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(12) as ex: res = dict(ex.map(fetch, syms()))
        (OUT / "manifest.json").write_text(json.dumps({"source": V, "window": [str(A), str(B)], "status": res}, indent=1))
        print(sum(v.startswith(("ok", "cached")) for v in res.values()), "of", len(res)); print({k: v for k, v in res.items() if v.startswith("missing")})
    else:
        S = [s for s in syms() if (OUT / f"{s}.parquet").exists()]
        with ProcessPoolExecutor(4) as ex: rows = [r for x in ex.map(one, MAJ + S) for r in x]
        d = pd.DataFrame(rows, columns=["sym", "shift", "T", "rung", "ret", "kind"]); d.to_parquet(HERE / "dip_breadth_fills.parquet"); out = {}
        for w, a, b in (("OOS", "2026-10-09", "2026-12-23"), ("ref_year", "2025-09-24", "2026-09-24")):
            q = d[(d["T"] >= pd.Timestamp(a, tz="UTC")) & (d["T"] < pd.Timestamp(b, tz="UTC"))]
            for g, z in (("majors", q[q.sym.isin(MAJ)]), ("alts", q[~q.sym.isin(MAJ)])):
                out[f"{w}/{g}"] = stat(z); print(w, g, out[f"{w}/{g}"], flush=True)
                out[f"{w}/{g}/rungs"] = {str(r): stat(z[z.rung == r]) for r in RUNGS}
        (HERE / "results_dip_breadth.json").write_text(json.dumps(out, indent=1))
