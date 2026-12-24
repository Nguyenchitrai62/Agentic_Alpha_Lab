"""D1 / D2 of PLAN.md. stockdip.py sel | conf"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; A = R / "data/raw/newsources_20261224"; k = pd.read_parquet(A / "tradfi_1h.parquet"); L = pd.read_parquet(A / "tradfi_list.parquet"); print(L.type.value_counts().to_dict(), k.columns.tolist()); k = k[k.s.isin(set(L[L.type == "EQUITY"].s))].drop_duplicates(["s", "t"]).sort_values(["s", "t"])
CUT = pd.Timestamp("2026-08-15", tz="UTC"); sel = sys.argv[1] == "sel"; H = pd.Timedelta(hours=1); M, T, ADV, SIZE = .0002, .00055, .0001, .025
k["w"] = (k.t - 2 * H).dt.floor("4h") + 2 * H; k["dv"] = k.qv.astype(float); vol = k.groupby([k.t.dt.floor("D"), "s"]).dv.sum().unstack().rolling(5, min_periods=3).sum().shift(1); top = vol.rank(axis=1, ascending=False) <= 30
W = k.groupby(["s", "w"]).agg(o=("open", "first"), c=("close", "last"), n=("t", "size")).reset_index(); W = W[W.n == 4]; W["hr"] = W.w.dt.hour; dow = W.w.dt.dayofweek
wkend = (dow == 5) | (dow == 6) | ((dow == 4) & (W.hr >= 22)); W["cls"] = np.where(wkend & ~((dow == 6) & (W.hr == 22)), "weekend", np.where(W.hr.isin([22, 2, 6]), "night", "open")); W["r"] = W.c / W.o - 1; W["sd"] = W.groupby(["s", "cls"]).r.transform(lambda x: x.rolling(30, min_periods=20).std().shift(1))
W["top"] = [bool(top.at[a.floor("D"), s]) if a.floor("D") in top.index else False for a, s in zip(W.w, W.s)]; W = W[W.top & W.sd.gt(0) & ((W.w < CUT) if sel else (W.w >= CUT))]; B = {s: g.set_index("t")[["open", "high", "low", "close"]].astype(float) for s, g in k.groupby("s")}
rows = []
for s, w, o, sd, cl in zip(W.s, W.w, W.o, W.sd, W.cls):
    b = B[s].loc[w:w + 3 * H].to_numpy()
    if b[:, 2].min() >= o * (1 - 3 * sd): continue
    for m in (3, 4):
        L0 = o * (1 - m * sd); hit = np.flatnonzero(b[:, 2] < L0)
        if not len(hit): continue
        i = hit[0]; tp, sl = L0 * (1 + sd), L0 * (1 - 8 * sd); ex, why, fee = b[3, 3], "time", T
        for j in range(i, 4):
            if b[j, 2] <= sl: ex, why = min(sl, b[j, 0]) if j > i else sl, "sl"; break
            if j > i and b[j, 1] > tp: ex, why, fee = tp, "tp", M; break
        rows.append((s, w, m, cl, ex / L0 - 1 - M - fee - ADV, why, sd))
d = pd.DataFrame(rows, columns="s w m cls ret why sd".split()); rng = np.random.default_rng(0); wk = pd.Index(sorted(W.w.dt.floor("D").unique()))
for n, c in (("D1 market shut", ["night", "weekend"]), ("   night", ["night"]), ("   weekend", ["weekend"]), ("D2 market open", ["open"])):
    z = d[d.cls.isin(c)]
    if len(z) < 5: print(n, "fills", len(z)); continue
    x = SIZE * z.groupby(z.w.dt.floor("D")).ret.sum().reindex(wk, fill_value=0); e = (1 + x).cumprod(); V = W[W.cls.isin(c)].r.to_numpy() - M - T - ADV; mc = np.array([rng.choice(V, len(z)).mean() for _ in range(2000)])
    print(n, json.dumps(dict(fills=len(z), windows=int(z.w.nunique()), names=int(z.s.nunique()), bp=round(1e4 * z.ret.mean(), 1), win=round(float((z.ret > 0).mean()), 2), why=z.why.value_counts().to_dict(), mo=round(100 * (e.iloc[-1] ** (30.4 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 365 ** .5), 2), t=round(float(x.mean() / x.std() * len(x) ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1), days=len(x), control_p95_bp=round(1e4 * float(np.percentile(mc, 95)), 1), worst_day=round(100 * float(x.min()), 2), months={str(a): round(100 * float(b), 2) for a, b in x.groupby(x.index.strftime("%m")).sum().items()})))
