"""1m USD-M klines 2026-09-24 .. last complete UTC day: monthly archives where they exist, daily after that (CHECKSUM verified)."""
import hashlib, importlib.util, io, json, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd, requests

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data/raw/majors_1m_oos_20261224"
spec = importlib.util.spec_from_file_location("score_oos", ROOT / "research/diagnostics/oc_bookoos/score_oos.py")
so = importlib.util.module_from_spec(spec); spec.loader.exec_module(so)
START = pd.Timestamp("2026-09-24", tz="UTC")


def get(url):
    for _ in range(4):
        try:
            r = requests.get(url, timeout=120)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            c = requests.get(url + ".CHECKSUM", timeout=60); c.raise_for_status()
            sha = hashlib.sha256(r.content).hexdigest()
            if sha != c.text.split()[0].strip().lower():
                raise RuntimeError("checksum mismatch " + url)
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                return so.parse_vision_csv(z.read(z.namelist()[0])), sha
        except requests.RequestException as e:
            err = e
    raise err


def one(sym, end):
    frames, files = [], {}
    for m in pd.period_range(START.tz_localize(None), end.tz_localize(None), freq="M"):
        u = f"{so.VISION}/monthly/klines/{sym}/1m/{sym}-1m-{m}.zip"
        got = get(u)
        if got is not None:
            frames.append(got[0]); files[u] = got[1]; continue
        a = max(START, m.start_time.tz_localize("UTC")); b = min(end, (m + 1).start_time.tz_localize("UTC"))
        for d in so.day_list(a, b):
            u = f"{so.VISION}/daily/klines/{sym}/1m/{sym}-1m-{d}.zip"
            got = get(u)
            if got is None:
                raise RuntimeError("not archived: " + u)
            frames.append(got[0]); files[u] = got[1]
    k = pd.concat(frames).drop_duplicates("open_time").sort_values("open_time")
    k = k[(k.open_time >= START) & (k.open_time < end)].reset_index(drop=True)
    miss = pd.date_range(START, end, freq="1min", inclusive="left").difference(pd.DatetimeIndex(k.open_time))
    if len(miss):
        raise RuntimeError(f"{sym}: {len(miss)} missing minutes, first {miss[0]}")
    k.to_parquet(OUT / f"{sym}_1m_oos.parquet", index=False)
    return sym, {"rows": len(k), "first": str(k.open_time.iloc[0]), "last": str(k.open_time.iloc[-1]), "files": files}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    end = pd.Timestamp.now(tz="UTC").floor("1D")
    with ThreadPoolExecutor(5) as ex:
        res = dict(ex.map(lambda s: one(s, end), so.SYMS))
    (OUT / "manifest.json").write_text(json.dumps({"window": [str(START), str(end)], "symbols": res}, indent=1))
    print({s: (r["rows"], r["last"]) for s, r in res.items()})
