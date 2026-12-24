"""I1 I2 T1 V1 G1 of PLAN.md. stocks.py sel | conf [rows]"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[3]; A = R / "data/raw"; sel = sys.argv[1] == "sel"; rows = sys.argv[2:] or ["I1", "I2", "T1", "V1", "G1"]; C, FIN = .00105, .0003; ER = "SPY QQQ IWM SMH EWY EWJ".split()
d = pd.read_parquet(A / "newsources_20261224/yahoo.parquet"); d["day"] = d.date.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None); d = d.drop_duplicates(["s", "day"]); k = d.adj / d.close
X = {n: (d.assign(v=(d[n] * k) if n != "volume" else d.volume)).pivot(index="day", columns="s", values="v") for n in ("open", "high", "low", "close", "volume")}; cal = X["close"].index[X["close"].SPY.notna()]; X = {n: v.loc[cal] for n, v in X.items()}; cl, op = X["close"], X["open"]
gap = pd.Series(cal, cal).diff().shift(-1).dt.days.fillna(1); lo, hi = ("2010-01-01", "2023-12-31") if sel else ("2024-01-01", "2025-12-31")
def pnl(W, fill, cl=cl, op=op):
    """W = position decided at the close of the day. close fill: earns close t -> t+1. open fill: position effective from open t+1. Long financing by calendar day."""
    fin = W.clip(lower=0).mul(gap.reindex(W.index), axis=0).sum(axis=1) * FIN; cost = W.diff().abs().fillna(W.abs()).sum(axis=1) * C
    if fill == "close": return ((W * (cl.shift(-1) / cl - 1).fillna(0)).sum(axis=1) - fin - cost).shift(1).fillna(0)
    p = W.shift(1).fillna(0); return ((p * (op / cl.shift(1) - 1).fillna(0)).sum(axis=1) + (W * (cl.shift(-0) * 0 + 0)).sum(axis=1)) if False else ((W.shift(2).fillna(0) * (op / cl.shift(1) - 1).fillna(0)).sum(axis=1) + (p * (cl / op - 1).fillna(0)).sum(axis=1) - (fin + cost).shift(1).fillna(0))
def st(x): x = x.loc[lo:hi]; e = (1 + x).cumprod(); y = x.groupby(x.index.year).sum() * 100; return dict(mo=round(100 * (e.iloc[-1] ** (21 / len(x)) - 1), 2), sharpe=round(float(x.mean() / x.std() * 252 ** .5), 2), dd=round(100 * float((1 - e / e.cummax()).max()), 1), pos=round(float((y > 0).mean()), 2), years={int(a): round(b, 1) for a, b in y.items()})
def state(buy, sell, cap=10):
    b, s = buy.to_numpy(), sell.to_numpy(); o = np.zeros(b.shape); n = np.zeros(b.shape[1], int)
    for i in range(len(b)):
        for j in range(b.shape[1]):
            if n[j] and (s[i, j] or n[j] >= cap): n[j] = 0
            elif n[j]: n[j] += 1
            elif b[i, j]: n[j] = 1
            o[i, j] = n[j] > 0
    return pd.DataFrame(o, buy.index, buy.columns)
rng = np.random.default_rng(0)
def report(n, W, **kw):
    a, b = pnl(W, "close", **kw), pnl(W, "open", **kw); L = W.loc[lo:hi]; V = L.to_numpy(); c = {q: v.loc[lo:hi] for q, v in (kw or dict(cl=cl, op=op)).items()}; mc = []
    for _ in range(1000):
        s = pd.DataFrame(np.roll(V, int(rng.integers(30, len(V) - 30)), axis=0), L.index, L.columns); z = pnl(s, "close", **c); mc.append(z.mean() / z.std() * 252 ** .5)
    tr = int(((W.diff() > 0) | (W.diff() < 0) & (W < 0)).loc[lo:hi].sum().sum()); g = float((pnl(W, "close", **kw) + 0).loc[lo:hi].sum()); s = st(a); print(n, json.dumps(s), "| next open:", st(b)["sharpe"], st(b)["mo"], "| shift p50 / p95", np.round(np.percentile(mc, [50, 95]), 2), "| trades", tr, "| in market", round(float((L != 0).to_numpy().mean()), 2), "| net per trade, % of its notional", round(100 * g / max(tr, 1) / max(float(L.abs().to_numpy()[L.to_numpy() != 0].mean()), 1e-9), 2)); return a
res = {}; c6, h6, l6 = cl[ER], X["high"][ER], X["low"][ER]
if "I1" in rows: ib = (c6 - l6) / (h6 - l6).replace(0, np.nan); res["I1"] = report("I1", state(ib < .2, ib > .8) / 6)
if "I2" in rows:
    dl = c6.diff(); u = dl.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); w = (-dl).clip(lower=0).ewm(alpha=.5, adjust=False).mean(); rsi = 100 * u / (u + w); res["I2"] = report("I2", state((rsi < 10) & (c6 > c6.rolling(200).mean()), c6 > c6.rolling(5).mean()) / 6)
if "T1" in rows:
    m = pd.Series(cal.to_period("M"), cal); fr = m.groupby(m).cumcount(); bk = m[::-1].groupby(m[::-1]).cumcount()[::-1]; on = ((bk <= 1) | (fr < 2)).astype(float); res["T1"] = report("T1", pd.DataFrame({"SPY": on * .5, "QQQ": on * .5}))
if "V1" in rows:
    v = pd.read_parquet(A / "slowtrades_20261224/vix.parquet"); v["day"] = v.date.dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None); P = {n: v.drop_duplicates(["s", "day"]).pivot(index="day", columns="s", values=n).reindex(cal) for n in ("open", "close")}; u = P["close"][["UVXY"]]; uo = P["open"][["UVXY"]]; r = (u.shift(-1) / u - 1).UVXY.fillna(0).to_numpy(); con = (P["close"]["^VIX"] < P["close"]["^VIX3M"]).to_numpy() & u.UVXY.notna().to_numpy(); wk = cal.isocalendar().week.to_numpy(); w = np.zeros(len(cal)); q = 0.
    for i in range(len(cal)):
        if not con[i]: q = 0.
        elif q == 0 or (i and wk[i] != wk[i - 1]): q = -.2
        w[i] = q; q = q * (1 + r[i]) if q else 0.
    lo = "2012-01-01" if sel else lo; res["V1"] = report("V1", pd.DataFrame({"UVXY": w}, cal), cl=u, op=uo); print("   worst days %", (100 * res["V1"].loc[lo:hi]).nsmallest(4).round(1).to_dict()); lo = "2010-01-01" if sel else lo
if "G1" in rows:
    S = [s for s in cl.columns if s not in "SPY QQQ IWM SMH EWY EWJ FXI GLD SLV USO UNG XLE TQQQ SQQQ SOXL SOXS UPRO SPXU DIA EEM TLT".split()]; g = op[S] / cl[S].shift(1) - 1; big = X["volume"][S] > 3 * X["volume"][S].rolling(20).mean().shift(1); body = np.sign(cl[S] - op[S]); D = np.sign(g).where((g.abs() > .05) & big & (body == np.sign(g)), 0).fillna(0)
    def sim(D):
        W = np.zeros(D.shape); end = {}; dv = D.to_numpy()
        for i in range(len(dv)):
            end = {j: e for j, e in end.items() if e[0] > i}
            for j in np.flatnonzero(dv[i]):
                if j not in end and len(end) < 20: end[j] = (i + 20, dv[i, j])
            for j, e in end.items(): W[i, j] = .05 * e[1]
        W = pd.DataFrame(W, D.index, D.columns); W["SPY"] = -W.sum(axis=1); return W
    W = sim(D); a, b = pnl(W, "close", cl=cl[W.columns], op=op[W.columns]), pnl(W, "open", cl=cl[W.columns], op=op[W.columns]); mc = []; ok = cl[S].notna().to_numpy(); dv = D.to_numpy()
    for _ in range(200):
        z = np.zeros(dv.shape)
        for i in np.flatnonzero((dv != 0).any(axis=1)): c = np.flatnonzero(ok[i]); s = dv[i][dv[i] != 0]; z[i, rng.choice(c, len(s), replace=False)] = s
        q = st(pnl(sim(pd.DataFrame(z, D.index, D.columns)), "close", cl=cl[W.columns], op=op[W.columns])); mc.append(q["sharpe"])
    f = (cl[S].shift(-20) / cl[S] - 1).sub(cl.SPY.shift(-20) / cl.SPY - 1, axis=0) * D; f = f.where(D != 0).loc[lo:hi]; print("G1", json.dumps(st(a)), "| next open:", st(b)["sharpe"], "| random p50 / p95", np.round(np.percentile(mc, [50, 95]), 2), "| events", int((D != 0).loc[lo:hi].sum().sum()), "| up / down gaps, gross % in 20 days", round(100 * float(f.where(D > 0).stack().mean()), 2), round(100 * float(f.where(D < 0).stack().mean()), 2)); res["G1"] = a
if len(res) > 1: print(pd.DataFrame(res).loc[lo:hi].corr().round(2).to_string())
