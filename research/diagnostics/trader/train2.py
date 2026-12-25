"""PLAN.md, generation 2: train.py taught by walk-forward forecasts for every coin; the shares of an anchor come with the constant that keeps the risk of the last 365 days. Public market data only."""
import glob, time, numpy as np, torch, torch.nn as nn
D = np.load(glob.glob("/kaggle/input/**/bars.npz", recursive=True)[0] if glob.glob("/kaggle/input/**/bars.npz", recursive=True) else "artifacts/kaggle_trader/data/bars.npz", allow_pickle=False); T0 = time.time(); dev = "cuda" if torch.cuda.is_available() else "cpu"
L, BURN, BS, EP, SEEDS, FEE = 192, 48, 256, 12, 6, 4e-4; coin, clock, T, sig, ret, trend, teach, real, have = (D[k] for k in ("coin", "clock", "T", "sig", "ret", "trend", "teach", "real", "have")); A = D["anchors"]; have0 = np.isfinite(teach); teach = np.nan_to_num(teach); ok = np.isfinite(sig) & (sig > 0); sg = np.where(ok, sig, 1.); R1 = np.where(ok, np.clip(ret / sg, -8, 8), 0.).astype("float32"); C1 = np.where(ok, FEE / sg, 0.).astype("float32")
def units(x, hv, c0):  # risk units by the signal's own past only
    v = np.abs(x); o = np.flatnonzero(hv); o = o[np.argsort(T[o], kind="stable")]; u_, st_ = np.unique(T[o], return_index=True); cs = np.r_[0., np.cumsum(v[o])]; un = np.full(len(T), c0); un[o] = ((cs[st_] + 2000 * c0) / (st_ + 2000))[np.searchsorted(u_, T[o])]; return (x / un * .4).astype("float32")
ri = units(real * sg, have, .0008); tc = units(teach, have0, .4)
key = coin * 10 + clock; cut = np.flatnonzero(np.diff(key)) + 1; ser = [(a, b) for a, b in zip(np.r_[0, cut], np.r_[cut, len(key)])]; DI, NE = torch.tensor(D["dir"].astype("float32")), torch.tensor(D["neu"].astype("float32")); nd, nn_ = DI.shape[1], NE.shape[1]; print("series", len(ser), "bars", len(T), "real", int(have.sum()), dev, flush=True)


class Net(nn.Module):
    def __init__(s, hi, d=128): super().__init__(); s.hi = hi; s.inp = nn.Sequential(nn.Linear(nd + nn_ + 3, d), nn.GELU()); s.gru = nn.GRU(d, d, 2, batch_first=True, dropout=.1); s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1)); nn.init.zeros_(s.out[1].weight); nn.init.constant_(s.out[1].bias, float(np.log(.9 / (hi - .9))))
    def forward(s, d, n, sigl, flag, h=None): ds = torch.diff(sigl, dim=1, prepend=sigl[:, :1]); x, h = s.gru(s.inp(torch.cat([d, n, sigl[..., None], ds[..., None], flag[..., None]], -1)), h); return s.hi * torch.sigmoid(s.out(x)[..., 0]), h


def money(a, s, r, c): w = a * s; return w * r - c * torch.abs(torch.diff(w, dim=1, prepend=w[:, :1]))
S = {0: torch.tensor(tc), 1: torch.tensor(ri)}; Rt, Ct = torch.tensor(R1), torch.tensor(C1)
def windows(lo, hi, src):  # starts of windows whose bars all lie in [lo, hi)
    o = []
    for a, b in ser:
        if src == 1 and coin[a] >= 5: continue
        j = np.flatnonzero((T[a:b] >= lo) & (T[a:b] < hi) & (have[a:b] if src else have0[a:b]))
        if len(j) >= L: o.append(np.arange(a + j[0], a + j[-1] - L + 2, 24))
    return np.concatenate(o) if o else np.zeros(0, int)
def batch(st, src): i = torch.tensor(st)[:, None] + torch.arange(L)[None]; q = [x[i].to(dev, non_blocking=True) for x in (DI, NE, S[src], Rt, Ct)]; return q + [torch.full(i.shape, float(src), device=dev)]


for hi_a, tag in ((1.5, "n"),):
    for ai, a in enumerate(A):
        end = a - 7 * 1440; val = end - 180 * 1440; tr = [windows(0, val - 7 * 1440, 0), windows(0, val - 7 * 1440, 1)]; va = [windows(val, end, 0)[::3], windows(val, end, 1)[::2]]; b0 = S[0] * Rt; m = np.concatenate([(np.arange(x, x + L)) for x in tr[0][::4]]); base = (S[0][m] * Rt[m] - Ct[m] * .1 * S[0][m].abs()).numpy(); mu, var = float(base.mean()), float(base.var()); lam = max(mu / var, .001); print(f"{tag} anchor {ai} windows {len(tr[0])} + {len(tr[1])}, val {len(va[0])} + {len(va[1])}, base mean {mu:.4f} var {var:.3f} lambda {lam:.4f}", flush=True)
        te0, te1 = a, A[ai + 1] if ai + 1 < len(A) else 10 ** 12; P = {}
        for sd in range(SEEDS):
            torch.manual_seed(sd); rng = np.random.default_rng(100 * ai + sd); net = Net(hi_a).to(dev); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=.05); best = (-1e9, 0, None); log = []
            def util(q): d, n, s, r, c, f = q; y = money(net(d, n, s, f)[0], s, r, c)[:, BURN:]; return y - lam / 2 * y ** 2
            def check():
                net.eval(); u, w = 0., 0.
                with torch.no_grad():
                    for src, wt in ((0, 1.), (1, 4.)):
                        for k in range(0, len(va[src]), 1024): q = batch(va[src][k:k + 1024], src); v = util(q); u += wt * float(v.sum()); w += wt * v.numel()
                net.train(); return u / w
            best = (check(), 0, {k: v.clone() for k, v in net.state_dict().items()}); log.append(best[0])
            for e in range(1, EP + 1):
                o = [(0, x) for x in np.array_split(rng.permutation(tr[0] + 0), max(1, len(tr[0]) // BS))] + ([(1, x) for x in np.array_split(rng.permutation(np.repeat(tr[1], 4)), max(1, 4 * len(tr[1]) // BS))] if len(tr[1]) else [])
                for z in rng.permutation(len(o)):
                    src, st = o[z]; q = batch(st, src); fl = torch.tensor(rng.choice([-1., 1.], len(st)), dtype=torch.float32, device=dev)[:, None]; q[0] = q[0] * fl[..., None]; q[2] = q[2] * fl; q[3] = q[3] * fl; l = -util(q).mean(); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step()
                u = check(); log.append(u)
                if u > best[0]: best = (u, e, {k: v.clone() for k, v in net.state_dict().items()})
                for g in opt.param_groups: g["lr"] *= .8
            net.load_state_dict(best[2]); net.eval(); print(f"   {tag} anchor {ai} seed {sd} passes {best[1]} validation x1e4 start {1e4 * log[0]:.1f} best {1e4 * best[0]:.1f} last {1e4 * log[-1]:.1f} {time.time() - T0:.0f}s", flush=True)
            with torch.no_grad():
                for x, y in ser:
                    if coin[x] >= 5: continue
                    j = np.arange(max(x, x + int(np.searchsorted(T[x:y], te0)) - 2600), x + int(np.searchsorted(T[x:y], te1))); hv = torch.tensor(have[j]); f = hv.float()[None].to(dev); d, n, s = DI[j][None].to(dev), NE[j][None].to(dev), torch.where(hv, S[1][j], S[0][j])[None].to(dev); o = (net(d, n, s, f)[0] + net(-d, n, -s, f)[0])[0].cpu().numpy() / 2; g = T[j] >= te0 - 365 * 1440
                    for q, v in zip(j[g], o[g]): P.setdefault(int(q), np.zeros(2))[sd // 3] += v / 3
        row = np.array(sorted(P)); p = np.array([P[r] for r in row], "float32"); old = T[row] < te0; sg_ = np.where(have[row], ri[row], tc[row])[old]; kc = np.minimum(1.5, [np.sqrt((sg_ ** 2).mean() / max(((sg_ * p[old, q]) ** 2).mean(), 1e-9)) for q in (0, 1)]); row, p = row[~old], p[~old]; print(f"   {tag} anchor {ai} constant that keeps the risk {kc.round(3).tolist()} over {int(old.sum())} bars", flush=True); np.savez_compressed(f"share_{tag}_{ai}.npz", T=T[row], coin=coin[row], clock=clock[row], p0=p[:, 0], p1=p[:, 1], k=kc); w = have[row] & (np.abs(ri[row]) > 0)
        if ai < 4:  # selection years only: vectorised result per bar of the real signal, no execution detail
            s, r = ri[row][w], R1[row][w]; f = lambda x: f"{(x * s * r).mean() / (x * s * r).std() * 2190 ** .5:.2f}"; print(f"ANCHOR {tag} {ai} share mean {p[w].mean(0).round(3).tolist()} sd {p[w].std(0).round(3).tolist()} between trainings {np.corrcoef(p[w].T)[0, 1]:.2f} | gross Sharpe always-1 {f(1.)} network {f(p[w][:, 0])} / {f(p[w][:, 1])} {time.time() - T0:.0f}s", flush=True)
print("DONE", f"{time.time() - T0:.0f}s")
