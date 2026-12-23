"""Incrementally append closed 4h Deribit BTC option-trade aggregates to data/raw/deribit_opt_20260926/BTC_options_4h.parquet.

Uses the same public endpoint and aggregation as research/mj/fetch_deribit_options_4h.py; only bars after the last
stored bar and fully closed (end <= now) are fetched. Safe to run every 4h (idempotent).
"""

from __future__ import annotations

import importlib.util
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data/raw/deribit_opt_20260926/BTC_options_4h.parquet"
spec = importlib.util.spec_from_file_location("fetch_deribit", ROOT / "research/mj/fetch_deribit_options_4h.py")
fd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fd)


CHUNK = 24  # 4h bars fetched and saved together: a long catch-up that is interrupted keeps every finished chunk
WORKERS = 3


def _window(cur: str, w0: pd.Timestamp) -> pd.DataFrame:
    tr = fd.fetch_window(requests.Session(), cur, int(w0.timestamp() * 1000), int((w0 + pd.Timedelta(hours=4)).timestamp() * 1000) - 1)
    return fd.aggregate(tr)


def update(cur: str = "BTC") -> int:
    full = pd.read_parquet(FILE)
    full["bar"] = pd.to_datetime(full["bar"], utc=True)
    now = pd.Timestamp.now(tz="UTC")
    todo = list(pd.date_range(full["bar"].max() + pd.Timedelta(hours=4), now.floor("4h") - pd.Timedelta(hours=4), freq="4h"))
    n_new = 0
    for i in range(0, len(todo), CHUNK):
        with ThreadPoolExecutor(WORKERS) as ex:  # ordered; any failed window raises before its chunk is saved (no silent gap)
            new = [a.reset_index(names="bar") for a in ex.map(lambda w: _window(cur, w), todo[i:i + CHUNK]) if len(a)]
        if not new:
            continue
        full = pd.concat([full] + new, ignore_index=True)
        full["bar"] = pd.to_datetime(full["bar"], utc=True)
        full = full.drop_duplicates("bar", keep="last").sort_values("bar").reset_index(drop=True)
        tmp = FILE.with_suffix(".tmp")
        full.to_parquet(tmp, index=False)
        tmp.replace(FILE)
        n_new += sum(len(x) for x in new)
        if len(todo) > CHUNK:
            print(f"options catch-up: {min(i + CHUNK, len(todo))}/{len(todo)} bars", flush=True)
    return n_new


if __name__ == "__main__":
    print("appended bars:", update())
