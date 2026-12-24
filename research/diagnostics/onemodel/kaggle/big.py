"""PLAN.md, model BIG: one causal transformer on the 4h candles of all crypto perps, fine-tuned on the five majors. One training per anchor and seed. Public market data only."""
import glob, json, math, time, numpy as np, torch, torch.nn as nn
D = np.load(glob.glob("/kaggle/input/**/perps4h.npz", recursive=True)[0], allow_pickle=False); T0 = time.time(); dev = "cuda"; torch.backends.cuda.matmul.allow_tf32 = True
names = [str(x) for x in D["names"]]; off = D["offsets"]; X = torch.tensor(D["x"], dtype=torch.float16); Y = torch.tensor(D["y"], dtype=torch.float32); t = D["t"]  # t = open time in 4h units; x = inputs known at the close of bar t; y = scaled move from open(t+1), nan if unknown
HZ = (6, 18, 42, 84); L, WARM, EMB = 256, 64, 144; MAJ = [names.index(s) for s in ("BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")]; ANCH = [int(a) for a in D["anchors"]]; SEEDS = 3; NF = X.shape[1]
print("coins", len(names), "bars", len(X), "inputs", NF, torch.cuda.get_device_name(0), flush=True)


class Net(nn.Module):
    def __init__(s, d=256, n=6, h=8):
        super().__init__(); s.inp = nn.Linear(NF, d); s.pos = nn.Parameter(torch.randn(1, L, d) * .02); s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, h, 4 * d, .1, "gelu", batch_first=True, norm_first=True), n); s.norm = nn.LayerNorm(d); s.out = nn.Linear(d, len(HZ)); s.register_buffer("mask", torch.triu(torch.ones(L, L, dtype=torch.bool), 1))
    def forward(s, x): z = s.inp(x) + s.pos[:, :x.shape[1]]; k = x.shape[1]; return s.out(s.norm(s.enc(z, mask=s.mask[:k, :k], is_causal=True)))


def windows(coins, cut, rng):
    """Random-offset windows of L bars; labels count only where they END before the cut (a bar needs its last label known by then)."""
    w = []
    for c in coins:
        a, b = int(off[c]), int(off[c + 1]); b = a + int(np.searchsorted(t[a:b], cut));
        if b - a < L + 90: continue
        s0 = a + int(rng.integers(0, 128)); w += list(range(s0, b - L + 1, 128)); w.append(b - L)
    return np.array(w)
def train(net, coins, cut, epochs, lr, bs, seed):
    rng = np.random.default_rng(seed); opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=.05); n = len(windows(coins, cut, rng)); steps = epochs * math.ceil(n / bs); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1., (i + 1) / 200) * .5 * (1 + math.cos(math.pi * min(1., i / max(1, steps))))); net.train(); tt = torch.tensor(t)
    for e in range(epochs):
        w = windows(coins, cut, rng); rng.shuffle(w); tot = cnt = 0.
        for i in range(0, len(w), bs):
            ix = torch.tensor(w[i:i + bs])[:, None] + torch.arange(L); x, y = X[ix].float().to(dev), Y[ix].to(dev); lim = torch.stack([tt[ix] + h + 1 < cut for h in HZ], -1).to(dev); m = torch.isfinite(y) & lim; m[:, :WARM] = False
            with torch.autocast("cuda", dtype=torch.float16): p = net(x)
            l = nn.functional.smooth_l1_loss(p.float()[m], y[m]); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step(); tot += float(l.detach()); cnt += 1
        print(f"   epoch {e} windows {len(w)} loss {tot / max(cnt, 1):.4f} {time.time() - T0:.0f}s", flush=True)
@torch.no_grad()
def predict(net, c, lo, hi):
    a, b = int(off[c]), int(off[c + 1]); i0, i1 = a + int(np.searchsorted(t[a:b], lo)), a + int(np.searchsorted(t[a:b], hi)); net.eval(); out = np.full((i1 - i0, len(HZ)), np.nan, np.float32); step = 32
    for s in range(i0, i1, 32 * 64):
        ends = [min(e + step, i1) for e in range(s, min(s + 32 * 64, i1), step)]; ends = [e for e in ends if e - L >= a]
        if not ends: continue
        p = net(torch.stack([X[e - L:e] for e in ends]).float().to(dev)).float().cpu().numpy()
        for e, q in zip(ends, p): k = max(i0, e - step); out[k - i0:e - i0] = q[L - (e - k):]
    return t[i0:i1], out
rank = lambda v: np.argsort(np.argsort(v)); rows = {}
print("weights", sum(p.numel() for p in Net().parameters()), flush=True)
for ai, A in enumerate(ANCH):
    cut = A - EMB; hi = ANCH[ai + 1] if ai + 1 < len(ANCH) else 10 ** 9; acc = {c: 0. for c in MAJ}
    for sd in range(SEEDS):
        torch.manual_seed(sd); net = Net().to(dev); train(net, range(len(names)), cut, 6, 3e-4, 128, 100 * ai + sd); train(net, MAJ, cut, 5, 5e-5, 32, 500 + 100 * ai + sd)
        for c in MAJ: tm, o = predict(net, c, A, hi); acc[c] = acc[c] + o / SEEDS; rows[(ai, c)] = tm
        del net; torch.cuda.empty_cache()
    pr = {c: acc[c] for c in MAJ}
    if ai < 4:  # selection years only; the most recent year is written out, never printed
        p = np.concatenate([pr[c][:, 1:].mean(1) for c in MAJ]); y = np.concatenate([Y[int(off[c]) + int(np.searchsorted(t[int(off[c]):int(off[c + 1])], A)):][:len(rows[(ai, c)]), 2].numpy() for c in MAJ]); m = np.isfinite(p) & np.isfinite(y); print(f"ANCHOR {ai} rank correlation with the 7-day move {np.corrcoef(rank(p[m]), rank(y[m]))[0, 1]:.4f} on {m.sum()} rows {time.time() - T0:.0f}s", flush=True)
    np.savez_compressed(f"pred_{ai}.npz", **{f"{names[c]}_t": rows[(ai, c)] for c in MAJ}, **{f"{names[c]}_p": pr[c] for c in MAJ})
print("DONE", f"{time.time() - T0:.0f}s")
