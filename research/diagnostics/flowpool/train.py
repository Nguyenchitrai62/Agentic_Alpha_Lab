"""PLAN.md: pooled GRU that forecasts the move over 1, 3 and 7 days; VARIANT ALL or PRICE. Two trainings of three seeds. Public market data only."""
import glob, math, time, numpy as np, torch, torch.nn as nn
VARIANT = "ALL"
f = glob.glob("/kaggle/input/**/bars.npz", recursive=True); D = np.load(f[0] if f else "artifacts/kaggle_trader2/data/bars.npz", allow_pickle=False); T0 = time.time(); dev = "cuda" if torch.cuda.is_available() else "cpu"
L, BURN, BS, EP, SEEDS, STEP, HOR = 192, 48, 256, 6, 6, 24, (6, 18, 42); coin, clock, T, sig, ret = (D[k] for k in ("coin", "clock", "T", "sig", "ret")); A = D["anchors"]; ok = np.isfinite(sig) & (sig > 0)
DI, NE = D["dir"].astype("float32"), D["neu"].astype("float32")
if VARIANT == "PRICE": DI[:, 8:16] = 0.; NE[:, 8:16] = 0.  # taker shares and volumes away
DI, NE = torch.tensor(DI), torch.tensor(NE); key = coin * 10 + clock; cut = np.flatnonzero(np.diff(key)) + 1; ser = list(zip(np.r_[0, cut], np.r_[cut, len(key)])); Y = np.full((len(T), len(HOR)), np.nan, "float32")
for a, b in ser:  # row j is known at open j; the outcome starts there
    lr = np.r_[0., np.cumsum(np.log1p(np.nan_to_num(ret[a:b])))]
    for h_, h in enumerate(HOR): n = b - a - h; Y[a:a + n, h_] = (lr[h:h + n] - lr[:n]) / (np.where(ok[a:a + n], sig[a:a + n], np.nan) * h ** .5)
Y = np.clip(Y, -4, 4); W = np.isfinite(Y); Yt, Wt = torch.tensor(np.nan_to_num(Y)), torch.tensor(W.astype("float32")); print(VARIANT, "series", len(ser), "bars", len(T), dev, flush=True)


class Net(nn.Module):
    def __init__(s, d=160): super().__init__(); s.inp = nn.Sequential(nn.Linear(DI.shape[1] + NE.shape[1], d), nn.GELU(), nn.Dropout(.1)); s.gru = nn.GRU(d, d, 2, batch_first=True, dropout=.2); s.out = nn.Sequential(nn.LayerNorm(d), nn.Dropout(.2), nn.Linear(d, len(HOR)))
    def forward(s, d, n): return s.out(s.gru(s.inp(torch.cat([d, n], -1)))[0])


def windows(hi):  # starts of windows whose last 7-day outcome ends before hi
    o = []
    for a, b in ser:
        m = int(np.searchsorted(T[a:b], hi - 240 * max(HOR)))
        if m >= L: o.append(np.arange(a, a + m - L + 1, STEP))
    return np.concatenate(o)
rk = lambda v: np.argsort(np.argsort(v)); ic = lambda a, b: float(np.corrcoef(rk(a), rk(b))[0, 1])
for ai, a in enumerate(A):
    st = windows(a - 7 * 1440); hi = A[ai + 1] if ai + 1 < len(A) else 10 ** 12; P, scale = {}, np.zeros(2)
    for sd in range(SEEDS):
        torch.manual_seed(sd); rng = np.random.default_rng(100 * ai + sd); net = Net().to(dev); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=.05); steps = EP * math.ceil(len(st) / BS); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1., (i + 1) / 100) * .5 * (1 + math.cos(math.pi * min(1., i / steps)))); sq = []
        for e in range(EP):
            o = rng.permutation(st) + rng.integers(0, STEP, len(st)); o = np.minimum(o, st.max()); tot, seen = 0., 0; sq = []
            for i in range(0, len(o), BS):
                x = torch.tensor(o[i:i + BS])[:, None] + torch.arange(L)[None]; same = torch.tensor(key[x[:, 0].numpy()] == key[x[:, -1].numpy()]) & torch.tensor(T[x[:, -1].numpy()] + 240 * max(HOR) < a - 7 * 1440); x = x[same]
                if not len(x): continue
                fl = torch.tensor(rng.choice([-1., 1.], len(x)), dtype=torch.float32, device=dev)[:, None, None]; p = net(DI[x].to(dev) * fl, NE[x].to(dev))[:, BURN:]; y, w = Yt[x].to(dev)[:, BURN:] * fl, Wt[x].to(dev)[:, BURN:]; l = (w * (p - y) ** 2).sum() / w.sum(); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step(); tot += float(l.detach()) * len(x); seen += len(x); sq.append(float((p.detach().mean(-1) ** 2).mean()))
        net.eval(); g = sd // 3; scale[g] += np.sqrt(np.mean(sq)) / 3
        with torch.no_grad():
            for x, y in ser:
                j0 = int(np.searchsorted(T[x:y], a)); j1 = int(np.searchsorted(T[x:y], hi)); lo = int(np.searchsorted(T[x:y], a - 365 * 1440))
                if j1 <= j0: continue
                j = np.arange(x + max(0, lo - 200), x + j1); d, n = DI[j][None].to(dev), NE[j][None].to(dev); o = ((net(d, n) - net(-d, n))[0] / 2).cpu().numpy(); k = T[j] >= max(a - 365 * 1440, 0); P.setdefault((x, y), [j[k], np.zeros((2, int(k.sum()), len(HOR)), "float32")])[1][g] += o[k] / 3
        print(f"   anchor {ai} seed {sd} windows {len(st)} loss {tot / max(seen, 1):.4f} on {seen} {time.time() - T0:.0f}s", flush=True)
    row = np.concatenate([v[0] for v in P.values()]); p = np.concatenate([v[1] for v in P.values()], 1)
    if ai < 4:  # selection years only
        q = (T[row] >= a) & W[row].all(1); m = coin[row] < 5; print(f"ANCHOR {VARIANT} {ai} rank correlation 1 / 3 / 7 days: other coins", [[round(ic(p[g][q & ~m, h], Y[row][q & ~m, h]), 3) for h in range(3)] for g in (0, 1)], "majors", [[round(ic(p[g][q & m, h], Y[row][q & m, h]), 3) for h in range(3)] for g in (0, 1)], f"{time.time() - T0:.0f}s", flush=True)
    np.savez_compressed(f"pred_{ai}.npz", row=row, p0=p[0], p1=p[1], scale=scale)  # the 365 days before the anchor are inside the training years: used for the size of the signal only
print("DONE", f"{time.time() - T0:.0f}s")
