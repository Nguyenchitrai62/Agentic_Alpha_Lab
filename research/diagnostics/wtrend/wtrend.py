"""Wide trend sleeve (see PLAN.md).  wtrend.py dev | final ROW"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml"))
import model as m
COST, ADV, MAJ = m.COST, m.ADV, ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
F = m.frames(); C, P = F["close"], F["p"]; have = C.notna(); run = (~have).astype(int).rolling(6, min_periods=1).sum() >= 6
age = have.astype(int).cumsum(); age = age - age.where(run).ffill().fillna(0); C0 = C.ffill(limit=5).where(age > 0); r = np.log(C0).diff().where(age > 1)
vol = r.rolling(30, min_periods=25).std() * np.sqrt(365); qv = F["qv"].rolling(30, min_periods=25).median(); BASE = (age >= 60) & have & F["qv"].gt(0) & vol.gt(.05) & qv.notna()

def t1():
    out = 0
    for a, b in ((8, 24), (16, 48), (32, 96)):
        e = lambda n: C0.ewm(alpha=1 / n, min_periods=min(n, 48)).mean()
        y = (e(a) - e(b)) / C0.rolling(63, min_periods=45).std(); z = y / y.rolling(252, min_periods=30).std(); out = out + z * np.exp(-z ** 2 / 4) / .89 / 3
    return out.clip(-1, 1)

def t2():
    hi, lo, c = F["high"].to_numpy(), F["low"].to_numpy(), C0.to_numpy(); tot = np.zeros_like(c); cnt = np.zeros_like(c)
    for n in (5, 10, 20, 30, 60, 90, 150, 250, 360):
        U = C0.rolling(n, min_periods=n).max().to_numpy(); L = C0.rolling(n, min_periods=n).min().to_numpy(); mid = (U + L) / 2; pos = np.zeros(c.shape[1], bool); st = np.full(c.shape[1], -np.inf)
        for t in range(len(c)):
            ok = np.isfinite(U[t]) & np.isfinite(c[t]); new = ok & ~pos & (c[t] >= U[t]); stay = ok & pos & (c[t] > st)
            st = np.where(new, mid[t], np.where(stay, np.fmax(st, mid[t]), -np.inf)); pos = new | stay; tot[t] += pos; cnt[t] += ok
    return pd.DataFrame(tot / np.maximum(cnt, 1), index=C.index, columns=C.columns)

def book(sig, U):
    """Day d row of `sig` and `U` already use closes up to d-1 only. Returns daily net returns indexed by the day on which the 04:00-04:00 holding ends."""
    v, M = vol.shift(1), P.ffill(); n = np.sqrt(U.sum(axis=1).clip(lower=1)); full = (.2 / v).where(U).div(n, axis=0).fillna(0).to_numpy(); tgt = np.nan_to_num(sig.where(U).to_numpy()) * full
    R = (M.shift(-1) / M - 1).fillna(0).to_numpy(); fh = F["f_hold"].fillna(0); fl, fs = fh.clip(lower=ADV).to_numpy(), (-fh).clip(lower=0).to_numpy(); can = P.notna().to_numpy()
    raw = (tgt * R).sum(1); s = pd.Series(raw).rolling(60, min_periods=40).std().shift(1).to_numpy() * np.sqrt(365); k = np.nan_to_num(np.where(s > 0, .2 / s, 0)); w = np.zeros(tgt.shape[1]); net, gross, to, L, S = ([] for _ in range(5))
    for t in range(len(tgt)):
        x = tgt[t] * k[t]; g = np.abs(x).sum(); q = min(1, 2 / g) if g > 0 else 1; x = x * q; band = .2 * full[t] * k[t] * q
        nw = np.where((np.abs(x - w) > band) | (x == 0), x, w); nw = np.where(can[t], nw, w); g = np.abs(nw).sum(); nw = nw * min(1, 2 / g) if g > 0 else nw
        d = np.abs(nw - w).sum(); pl = nw * R[t] - np.where(nw > 0, nw * fl[t], -nw * fs[t]); y = pl.sum() - COST * d; net.append(y); gross.append(g); to.append(d); L.append(pl[nw > 0].sum()); S.append(pl[nw < 0].sum()); w = nw * (1 + R[t]) / (1 + y)
    i = C.index + pd.Timedelta(days=1); return [pd.Series(a, index=i) for a in (net, gross, to, L, S)]

def yrs(x, a=0, b=4): return [m.st(x[(x.index > m.Y[k]) & (x.index <= m.Y[k + 1])]) for k in range(a, b)]
def cut(x, a, b): return x[(x.index > a) & (x.index <= b)]
def match(g, dd):
    lo, hi = .2, 2.0
    for _ in range(40):
        k = (lo + hi) / 2; lo, hi = (k, hi) if m.st(k * g)["dd"] < dd else (lo, k)
    return lo

if __name__ == "__main__":
    U30 = BASE & (qv.where(BASE).rank(axis=1, ascending=False) <= 30); UM = BASE.copy(); UM.loc[:, [c for c in UM if c not in MAJ]] = False
    a, b = t1(), t2(); SG = {"T1": a, "T2": b, "T3": (a.fillna(0) + b.fillna(0)) / 2}; G = m.g2(); res = {}
    row_list = ("T1", "T2", "T3") if sys.argv[1] == "dev" else (sys.argv[2],)
    for row in row_list:
        for tag, U in (("", U30), ("_majors", UM)):
            net, gr, to, L, S = book(SG[row].shift(1), U.shift(1).fillna(False).astype(bool))
            if sys.argv[1] == "dev":
                x = cut(net, m.Y[0], m.Y[4]); y = yrs(net); g = cut(G, m.Y[0], m.Y[4]); j = pd.concat([g, x], axis=1).dropna(); j.columns = ["g", "x"]; mix = j.g + .5 * j.x; k = match(j.g, m.st(mix)["dd"]); ref = k * j.g
                f = lambda q: [m.st(q[(q.index > m.Y[i]) & (q.index <= m.Y[i + 1])])["mo"] for i in range(4)]
                o = dict(all=m.st(x), years=y, corr_g2=round(float(j.corr().iloc[0, 1]), 3), gross=round(float(cut(gr, m.Y[0], m.Y[4]).mean()), 2), turnover_day=round(float(cut(to, m.Y[0], m.Y[4]).mean()), 3), long_ann=round(36500 * cut(L, m.Y[0], m.Y[4]).mean(), 1), short_ann=round(36500 * cut(S, m.Y[0], m.Y[4]).mean(), 1),
                         g2=dict(m.st(j.g), years=f(j.g)), mix=dict(m.st(mix), years=f(mix)), g2_same_dd=dict(m.st(ref), k=round(k, 3), years=f(ref)))
                o["pass"] = bool(o["all"]["sharpe"] >= 1 and sum(q["mo"] < 0 for q in y) <= 1 and o["mix"]["mo"] > o["g2_same_dd"]["mo"] and min(o["mix"]["years"]) > min(o["g2_same_dd"]["years"]))
            else: o = {n: m.st(cut(net, p, q)) for n, p, q in (("last_year", m.Y[4], m.Y[5]), ("unseen", m.Y[5], m.END))}; j = pd.concat([cut(G, m.Y[4], m.Y[5]), net], axis=1).dropna(); o["g2_last"] = m.st(j.iloc[:, 0]); o["mix_last"] = m.st(j.iloc[:, 0] + .5 * j.iloc[:, 1])
            res[row + tag] = o; print(row + tag, json.dumps(o), flush=True)
    (H / f"result_{'_'.join(sys.argv[1:])}.json").write_text(json.dumps(res, indent=1))
