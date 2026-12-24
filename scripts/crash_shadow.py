"""Live feed of the crash network: every minute, the size factor (x0.5 / x1 / x1.5) of every dip bid of the five majors on the four 4h clocks.

Model and inputs = research/diagnostics/rawnets (frozen 2026-12-24, trained on fills up to 2026-09-16): the 36 five-minute and 60 one-minute steps before the
minute in progress (coin and BTC) plus 15 summary values. The factor for minute E uses candles that closed before E only. tests/test_crash_shadow.py
rebuilds stored research fills with `inputs()` and must give the same numbers.
Public Binance USD-M candles only; never places orders. The paper bot reads the file through --crash-tilt and ignores it when it is older than 3 minutes.

  python scripts/crash_shadow.py --once     # one pass, prints the factors
  python scripts/crash_shadow.py            # loop, one pass a minute
"""
import torch  # before pandas (Windows DLL load order)

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
MODEL = ROOT / "models/frozen/crash_seq_20261224.pt"
CACHE = ROOT / "data/raw/binance_klines_cache"
OUT = ROOT / "artifacts/research/crash_shadow/crash_live.json"
LOG = ROOT / "artifacts/research/crash_shadow/changes.jsonl"
SYMS = ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
RUNGS = (2.5, 3.0, 3.5, 4.0, 5.0)
MIN = pd.Timedelta(minutes=1)
REACH = 2.0  # sigma: the model only knows bids about to fill (95 % of the training fills had the price within 1.8 sigma a minute before); farther bids keep x1
KEEP = 8 * 1440  # minutes kept in memory: 7-day volume mean + the 4 hours before
COLS = ["open", "high", "low", "close", "q", "tk"]


class Net(torch.nn.Module):
    """Same layers and names as research/diagnostics/rawnets/crash_final.py."""

    def __init__(s, d=128, n=4, h=4, nt=15):
        super().__init__()
        nn = torch.nn
        s.inp = nn.Linear(8, d)
        s.pos = nn.Parameter(torch.zeros(1, 97, d))
        s.tab = nn.Sequential(nn.Linear(nt, d), nn.GELU(), nn.Linear(d, d))
        s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, h, 4 * d, .2, "gelu", batch_first=True, norm_first=True), n, enable_nested_tensor=False)
        s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1))

    def forward(s, q, t):
        return s.out(s.enc(torch.cat([s.tab(t)[:, None], s.inp(q)], 1) + s.pos)[:, 0])[:, 0]


def load_model(path=MODEL):
    m = torch.load(path, map_location="cpu", weights_only=True)
    nets = []
    for st in m["states"]:
        n = Net()
        n.load_state_dict(st)
        nets.append(n.eval())

    def forecast(q, tab):
        z = ((torch.tensor(np.asarray(tab, "float32")) - m["mu"]) / m["sd"]).clamp(-8, 8)
        x = torch.tensor(np.asarray(q, "float32")) / 4
        with torch.no_grad():
            return (sum(n(x, z) for n in nets) / len(nets)).numpy()
    return forecast, tuple(m["cut"])


def factor(p, cut, gap=0.0):
    """gap = distance of the price above the bid in sigma."""
    return np.where(np.asarray(gap) > REACH, 1.0, np.where(p >= cut[1], 1.5, np.where(p <= cut[0], 0.5, 1.0)))


def steps(m):
    """Per-minute channels: log return, log range, volume against its 7-day mean, taker share. Input: closed 1m candles without holes."""
    lc = np.log(m["close"].to_numpy("float64"))
    q = m["q"].to_numpy("float64")
    av = pd.Series(q).rolling(10080, min_periods=1440).mean().to_numpy()
    tb = np.where(q > 0, m["tk"].to_numpy("float64") / np.maximum(q, 1e-9) - .5, 0.)
    return np.nan_to_num(np.stack([np.diff(lc, prepend=np.nan), np.log(m["high"].to_numpy("float64") / m["low"].to_numpy("float64")),
                                   np.log(q / np.maximum(av, 1e-9) + .05), np.nan_to_num(tb) * 4], 1)).astype("float32")


def window(a, g):
    """The 96 steps that end with the last row of a (36 five-minute steps, then 60 minutes), moves in units of sigma g."""
    n = len(a)
    z = a[n - 240:n - 60].reshape(36, 5, 4)
    f = np.concatenate([z[:, :, :1].sum(1), z[:, :, 1:2].max(1), z[:, :, 2:].mean(1)], 1)
    k = 1 / (g / 240 ** .5)
    return np.concatenate([f, a[n - 60:]]) * np.array([k, k, 1, 1], "float32")


def bar_stats(op):
    """sigma, its ratio to the 180-day median and the 7-day trend from the bar opens of one clock (last = the bar in progress)."""
    s = op.pct_change().rolling(360, min_periods=360).std()
    return float(s.iloc[-1]), float(s.iloc[-1] / s.rolling(1080, min_periods=360).median().iloc[-1]), float(np.log(op.iloc[-1]) - np.log(op.iloc[-43]))


def inputs(k1, opens, now):
    """Rows for the minute that starts at `now` (candles strictly before it). k1 = {symbol: 1m candles}, opens[clock] = bar opens (columns = symbols)."""
    past = {s: k1[s].loc[now - KEEP * MIN:now - MIN] for s in SYMS}
    for s, m in past.items():
        if len(m) < 1500 or m.index[-1] != now - MIN or (m.index[-1] - m.index[-1500]) != 1499 * MIN:
            raise ValueError(f"{s}: 1m candles before {now} are not complete")
    a = {s: steps(m) for s, m in past.items()}
    lc = {s: np.log(m["close"].to_numpy("float64")) for s, m in past.items()}
    q, tab, key = [], [], []
    for c in range(4):
        bar = (now - pd.Timedelta(hours=c)).floor("4h") + pd.Timedelta(hours=c)
        f = int((now - bar) / MIN)
        if not 16 <= f < 239:
            continue
        op = opens[c]
        if op.index[-1] != bar:
            raise ValueError(f"clock {c}: opens end at {op.index[-1]}, not {bar}")
        st = {s: bar_stats(op[s]) for s in SYMS}
        o0 = {s: float(op[s].iloc[-1]) for s in SYMS}
        down = sum(np.exp(lc[s][-1]) < o0[s] * (1 - 2.5 * st[s][0]) for s in SYMS)
        for s in SYMS:
            g, vr, tr = st[s]
            w = np.clip(np.concatenate([window(a[s], g), window(a["BTCUSDT"], g)], 1), -20, 20)
            z, b = lc[s], lc["BTCUSDT"]
            for r, k in enumerate(RUNGS):
                q.append(w)
                tab.append([k, np.log(g), vr, tr / g / 6.5, f / 240, np.sin(2 * np.pi * now.hour / 24), np.cos(2 * np.pi * now.hour / 24),
                            (np.exp(z[-1]) / o0[s] - 1) / g, float(down), (b[-1] - b[-f]) / g, (z[-1] - z[-6]) / g, (z[-1] - z[-31]) / g,
                            (z[-1] - z[-1441]) / g, 1.0, c])
                key.append((s, c, bar, r))
    return np.asarray(q, "float32"), np.nan_to_num(np.clip(np.asarray(tab, "float32"), -50, 50)), key


class Feed:
    """Closed 1m candles (8 days) and 1h opens (245 days) of the majors, topped up over REST."""
    URL = "https://fapi.binance.com/fapi/v1/klines"

    def __init__(self):
        self.s = requests.Session()
        self.k1, self.hours, self.hour = {}, None, None

    @staticmethod
    def frame(rows):
        d = pd.DataFrame(rows).iloc[:, [0, 1, 2, 3, 4, 7, 10]]
        d.columns = ["t", *COLS]
        d["t"] = pd.to_datetime(d["t"].astype("int64"), unit="ms", utc=True)
        return d.set_index("t").astype("float64")

    def get(self, sym, iv, **kw):
        r = self.s.get(self.URL, params=dict(symbol=sym, interval=iv, limit=1500, **kw), timeout=10)
        r.raise_for_status()
        return self.frame(r.json())

    def update(self, now):
        """Bring every coin up to the minute before `now`."""
        for s in SYMS:
            m = self.k1.get(s)
            if m is None:
                c = pd.read_parquet(CACHE / f"{s}_1m.parquet", columns=["open_time", "open", "high", "low", "close", "quote_volume", "taker_buy_quote_volume"])
                c.columns = ["t", *COLS]
                c["t"] = pd.to_datetime(c["t"], utc=True)
                m = c.drop_duplicates("t").set_index("t").sort_index().astype("float64").loc[now - (KEEP + 60) * MIN:]
            while m.index[-1] < now - MIN:
                start = m.index[-1] + MIN
                n = self.get(s, "1m", startTime=int(start.timestamp() * 1000))
                n = n[(n.index >= start) & (n.index < now)]
                if not len(n):
                    raise ValueError(f"{s}: minute {now - MIN} not published yet")
                m = pd.concat([m, n])
            self.k1[s] = m.iloc[-(KEEP + 60):]
        h = now.floor("h")
        if self.hour != h:
            from agentic_alpha_lab.data.binance_usdm import fetch_klines_cached
            o = {}
            for s in SYMS:
                k = fetch_klines_cached(s, "1h", (h - pd.Timedelta(days=245)).to_pydatetime(), h.to_pydatetime(), cache_dir=CACHE)
                x = k.assign(t=pd.to_datetime(k["open_time"], utc=True)).drop_duplicates("t").set_index("t")["open"].astype("float64")
                x = x[x.index < h]
                x.loc[h] = float(self.k1[s]["open"].loc[h]) if h in self.k1[s].index else np.nan
                o[s] = x
            o = pd.DataFrame(o).sort_index()
            if o.iloc[-1].isna().any():
                raise ValueError("open of the hour not published yet")
            self.hours, self.hour = o, h

    def opens(self):
        return {c: self.hours[(self.hours.index.hour - c) % 4 == 0] for c in range(4)}


def write(now, key, p, cut, last, gap):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    f = factor(p, cut, gap)
    rows = [dict(sym=s, clock=c, T=b.isoformat(), rung=RUNGS[r], mult=float(m), pred=round(float(v), 4), gap=round(float(d), 3))
            for (s, c, b, r), m, v, d in zip(key, f, p, gap)]
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(asof=now.isoformat(), model=MODEL.name, rows=rows)))
    os.replace(tmp, OUT)
    with open(LOG, "a", encoding="utf-8") as log:
        for x in rows:
            k = (x["sym"], x["clock"], x["T"], x["rung"])
            if last.get(k, 1.0) != x["mult"]:
                log.write(json.dumps(dict(t=now.isoformat(), **x)) + "\n")
            last[k] = x["mult"]
    for k in [k for k in last if pd.Timestamp(k[2]) < now - pd.Timedelta(hours=5)]:
        del last[k]
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    torch.set_num_threads(2)
    forecast, cut = load_model()
    feed, last, errors = Feed(), {}, 0
    while True:
        t0 = pd.Timestamp.now(tz="UTC")
        now = t0.floor("min")
        try:
            feed.update(now)
            q, tab, key = inputs(feed.k1, feed.opens(), now)
            rows = write(now, key, forecast(q, tab), cut, last, tab[:, 0] + tab[:, 7]) if key else []
            errors = 0
            if a.once or now.minute % 10 == 0:
                n = {m: sum(r["mult"] == m for r in rows) for m in (0.5, 1.0, 1.5)}
                print(f"{now:%m-%d %H:%M} bids {len(rows)} factors {n} in {(pd.Timestamp.now(tz='UTC') - t0).total_seconds():.1f}s", flush=True)
        except (requests.RequestException, ValueError, KeyError, OSError) as e:
            errors += 1
            print(f"{now:%m-%d %H:%M} no factors: {type(e).__name__}: {str(e)[:200]}", flush=True)
            if a.once:
                return 1
            if errors <= 3:  # the last minute may come a few seconds late
                time.sleep(4)
                continue
            if errors > 10:
                feed.k1, feed.hour = {}, None
        if a.once:
            return 0
        nxt = pd.Timestamp.now(tz="UTC").floor("min") + MIN + pd.Timedelta(seconds=2)
        time.sleep(max(1.0, (nxt - pd.Timestamp.now(tz="UTC")).total_seconds()))


if __name__ == "__main__":
    raise SystemExit(main())
