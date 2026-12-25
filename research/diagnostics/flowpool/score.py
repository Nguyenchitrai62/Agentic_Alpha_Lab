"""PLAN.md, judging: written before any forecast existed. Bar-by-bar accounts at equal risk, 72 other coins (majors shown)."""
from pathlib import Path
import numpy as np, pandas as pd
R = Path(__file__).resolve().parents[3]; Z = np.load(R / "artifacts/kaggle_trader2/data/bars.npz"); T, coin, clock, sig, ret, te = (Z[k] for k in ("T", "coin", "clock", "sig", "ret", "teach")); A = np.r_[Z["anchors"], T.max() + 1]; key = coin * 10 + clock; first = np.r_[True, key[1:] != key[:-1]]; good = np.isfinite(sig) & (sig > 0); sg = np.where(good, sig, 1.); r = np.nan_to_num(ret); te = np.nan_to_num(te)
def daily(s):  # hold what the first bar of each UTC day says
    d = T // 1440; new = first | (d != np.r_[-1, d[:-1]]); i = np.maximum.accumulate(np.where(new, np.arange(len(T)), 0)); return s[i]
def account(s, m):  # result per bar in % of one unit of risk per coin, averaged over the coins by day
    w = np.where(good, s / sg, 0.); w0 = np.r_[0., w[:-1]]; w0[first] = 0.; x = (w * r - 4e-4 * np.abs(w - w0))[m]; return pd.Series(x).groupby(T[m] // 1440).sum() / len(np.unique(key[m]))
SIG = {"teacher": te}
for v in ("all", "price"):
    for g in (0, 1):
        s, b = np.zeros(len(T)), np.zeros(len(T))
        for a in range(5):
            z = np.load(R / f"artifacts/kaggle_flow{v}/out/pred_{a}.npz"); row = z["row"]; q = np.clip(z[f"p{g}"].mean(1) / z["scale"][g], -1, 1); f = np.zeros(len(T)); f[row] = q; f = daily(f); past = np.zeros(len(T), bool); past[row] = T[row] < A[a]; now = (T >= A[a]) & (T < A[a + 1]); rms = lambda x: np.sqrt((x[past & good] ** 2).mean()); s[now] = f[now]; b[now] = .5 * f[now] / rms(f) + .5 * te[now] / rms(te)
        SIG[f"{v}{g + 1} alone"], SIG[f"{v}{g + 1} blend"] = s, b
yr = lambda d: np.searchsorted(A[:-1], d.index.to_numpy() * 1440 + 720, side="right") - 1
def risk(x): return x / x.groupby(yr(x)).transform("std")
def cmp(a, b):
    d = (a - b).dropna(); y = yr(d); mo = pd.to_datetime(d.index.to_numpy(), unit="D").to_period("M"); dv = d[y < 4]; e = dv.groupby(mo[y < 4]).sum(); return dict(gain=round(float(dv.mean() * 365 ** .5), 2), t=round(float(e.sum() / np.sqrt((e ** 2).sum())), 1), years=[round(float(d[y == k].mean() * 365 ** .5), 2) for k in range(5)])
for nm, m in (("72 other coins", coin >= 5), ("majors (shown only)", coin < 5)):
    m = m & (T >= A[0]); X = {k: risk(account(s, m)) for k, s in SIG.items()}; print("==", nm, "| Sharpe by year 2021 .. 2025")
    for k, x in X.items(): print(f"  {k:12s}", [round(float(x[yr(x) == y].mean() * 365 ** .5), 2) for y in range(5)], "" if k == "teacher" or "alone" in k else f"| against the teacher (Sharpe points, t by months, years) {cmp(x, X['teacher'])}")
    print("  flow: ALL less PRICE, mean of the trainings", cmp((X["all1 blend"] + X["all2 blend"]) / 2, (X["price1 blend"] + X["price2 blend"]) / 2), "alone", cmp((X["all1 alone"] + X["all2 alone"]) / 2, (X["price1 alone"] + X["price2 alone"]) / 2))
