"""newlist.py dev | final ROW   (see PLAN.md)"""
import json, sys, numpy as np, pandas as pd
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "xsml")); sys.path.insert(1, str(H.parent / "wtrend"))
import model as m
R = Path(__file__).resolve().parents[3]; D1 = pd.Timedelta(days=1); COIN, HEDGE, STOPX, ADV = .00155, .00075, .005, .0003
F = m.frames(); P, QV, FH = F["p"], F["qv"], F["f_hold"].fillna(0); G = P.index; first = QV.gt(0).idxmax(); first = first[first > pd.Timestamp("2020-01-02", tz="UTC")]
_h = {}
def bars(s):
    if s not in _h: _h[s] = pd.read_parquet(R / f"data/raw/um_all_20261224/{s}_4h.parquet", columns=["open_time", "open", "high"]).drop_duplicates("open_time").set_index("open_time").astype(float)
    return _h[s]

def events(hold):
    out = []
    for s, a in first.items():
        d = a + 3 * D1
        if d in G and np.isfinite(P.at[d, s]) and QV.loc[a:d - D1, s].median() >= 5e6: out.append((d, s, (hold - 3), QV.loc[a:d - D1, s].median()))
    return sorted(out, key=lambda e: (e[0], -e[3]))

def path(s, d, n):
    """Daily short-side value change per unit of entry notional: list of (day end, pnl, notional at start of the day), exit cost included in the last one."""
    b = bars(s); e = P.at[d, s]; stop = 1.5 * e; q0 = 1.0; out = []
    for k in range(n):
        t = d + k * D1
        if t + D1 > G[-1]: break
        x = b.loc[t + pd.Timedelta(hours=4):t + pd.Timedelta(hours=24)]; p1 = P.at[t + D1, s] if t + D1 in G else np.nan; pay = max(0., -FH.at[t, s]) * q0
        hit = x[x.high >= stop]
        if len(hit): px = max(stop, hit.open.iloc[0]) / e; out.append((t + D1, q0 - px - pay - px * (COIN + STOPX), q0)); return out, "stop"
        if not np.isfinite(p1) or QV.at[t, s] == 0:                                            # delisted / halted: leave at the last traded open
            px = (x.open.iloc[-1] / e) if len(x) else q0; out.append((t + D1, q0 - px - pay - px * COIN, q0)); return out, "gone"
        px = p1 / e; out.append((t + D1, q0 - px - pay - (px * COIN if k == n - 1 else 0), q0)); q0 = px
    return out, "time"

ALT = False
def _basket():
    ok = pd.DataFrame({c: G >= first.get(c, G[0]) + 120 * D1 for c in P.columns}, index=G) & P.notna() & MED.notna()
    W = (MED.where(ok).rank(axis=1, ascending=False) <= 20).astype(float); W = W.div(W.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    R1 = (P.shift(-1) / P - 1).where(W > 0).fillna(-.0); return W.to_numpy(), R1.to_numpy(), FH.clip(lower=ADV).to_numpy()
_b = []
def basket(act):
    """Long basket held over (04:00 d, 04:00 d+1], reset daily to the short notional; cost on the drifted turnover. Row t of the result = the holding that ends on day t."""
    if not _b: _b.extend(_basket())
    W, R1, C = _b; n = act.shift(-1).fillna(0).to_numpy()[:, None]; X = W * n; dr = np.vstack([np.zeros((1, X.shape[1])), X[:-1] * (1 + R1[:-1])])
    return pd.Series((X * R1 - X * C).sum(1) - np.abs(X - dr).sum(1) * .00105, G).shift(1).fillna(0)

def run(ev, size=.05):
    days = {}; kinds = {}; res = []; open_until = []                                            # entry notional as a share of the equity on that day; P&L relative to it
    act = pd.Series(0., G); pnl = pd.Series(0., G); 
    live = []
    for d, s, n, _ in ev:
        live = [z for z in live if z > d]
        if len(live) >= round(1 / size): continue
        pt, why = path(s, d, n)
        if not pt: continue
        kinds[why] = kinds.get(why, 0) + 1; live.append(pt[-1][0]); pnl[pt[0][0]] -= size * COIN; tot = 0
        for t, x, q in pt: pnl[t] += size * x; act[t] += size * q; tot += x
        res.append((d, s, why, tot - COIN))
    if ALT: h = basket(act)
    else:
        hr = .5 * (P["BTCUSDT"].shift(-1) / P["BTCUSDT"] - 1) + .5 * (P["ETHUSDT"].shift(-1) / P["ETHUSDT"] - 1); hf = .5 * FH["BTCUSDT"].clip(lower=ADV) + .5 * FH["ETHUSDT"].clip(lower=ADV)
        h = act * (hr - hf).shift(1).fillna(0) - (act.shift(-1).fillna(0) - act).abs() * HEDGE
    return pnl + h, pnl, h, act, pd.DataFrame(res, columns=["d", "s", "why", "ret"]), kinds

def control(ev, rng):
    out = []; age = {s: a for s, a in first.items()}
    for d, s, n, q in ev:
        c = [z for z in P.columns if z not in ("BTCUSDT", "ETHUSDT") and age.get(z, G[0]) + 120 * D1 < d and np.isfinite(P.at[d, z]) and MED.at[d, z] >= 5e6]
        if c: out.append((d, c[rng.integers(len(c))], n, q))
    return out
MED = QV.rolling(7, min_periods=5).median().shift(1)
cut = lambda x, a, b: x[(x.index > a) & (x.index <= b)]

if __name__ == "__main__":
    import wtrend as w
    g2 = m.g2(); res = {}; dev = sys.argv[1] == "dev"
    for row, hold in (("L30", 30), ("L60", 60), ("A60", 60)):
        ALT = row == "A60"
        if dev and len(sys.argv) > 2 and row != sys.argv[2]: continue
        if not dev and row != sys.argv[2]: continue
        lo, hi = (m.Y[0], m.Y[4]) if dev else (m.Y[4], m.END); ev = [e for e in events(hold) if lo <= e[0] < hi]; net, sh, hg, act, T, kinds = run(ev)
        if dev:
            x = cut(net, lo, hi); y = w.yrs(net); j = pd.concat([cut(g2, lo, hi), x], axis=1).dropna(); j.columns = ["g", "x"]; mix = j.g + .5 * j.x; k = w.match(j.g, m.st(mix)["dd"]); ref = k * j.g; ys = lambda q: [m.st(q[(q.index > m.Y[i]) & (q.index <= m.Y[i + 1])])["mo"] for i in range(4)]
            ctl = [m.st(cut(run(control(ev, np.random.default_rng(i)))[0], lo, hi))["mo"] for i in range(40)]
            o = dict(all=m.st(x), years=y, corr_g2=round(float(j.corr().iloc[0, 1]), 3), n=len(T), exits=kinds, win=round(float((T.ret > 0).mean()), 3), mean_short_pct=round(100 * T.ret.mean(), 2), median_short_pct=round(100 * T.ret.median(), 2), gross=round(float(cut(act, lo, hi).mean()), 2), short_sum=round(100 * cut(sh, lo, hi).sum(), 1),
                     hedge_sum=round(100 * cut(hg, lo, hi).sum(), 1), control_p50_p95=[round(float(np.quantile(ctl, q)), 2) for q in (.5, .95)], mix=dict(m.st(mix), years=ys(mix)), g2_same_dd=dict(m.st(ref), k=round(k, 3), years=ys(ref)))
            o["pass"] = bool(o["all"]["sharpe"] >= 1 and sum(q["mo"] < 0 for q in y) <= 1 and abs(o["corr_g2"]) < .3 and o["all"]["mo"] > o["control_p50_p95"][1] and o["mix"]["mo"] > o["g2_same_dd"]["mo"] and min(o["mix"]["years"]) > min(o["g2_same_dd"]["years"]))
        else:
            j = pd.concat([cut(g2, lo, m.Y[5]), net], axis=1).dropna(); o = dict(last_year=m.st(cut(net, lo, m.Y[5])), unseen=m.st(cut(net, m.Y[5], hi)), n=len(T), exits=kinds, win=round(float((T.ret > 0).mean()), 3), g2=m.st(j.iloc[:, 0]), mix=m.st(j.iloc[:, 0] + .5 * j.iloc[:, 1]))
        res[row] = o; print(row, json.dumps(o), flush=True)
    (H / f"result_{'_'.join(sys.argv[1:])}.json").write_text(json.dumps(res, indent=1))
