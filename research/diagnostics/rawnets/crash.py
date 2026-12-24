"""PLAN.md, models SEQ and GBM: will this dip fill rebound? Trained on the fills of about 75 coins, one training per anchor. Public market data only."""
import glob, math, time, numpy as np, torch, torch.nn as nn
from sklearn.ensemble import HistGradientBoostingRegressor
D = np.load(glob.glob("/kaggle/input/**/crash.npz", recursive=True)[0], allow_pickle=False); T0 = time.time(); dev = "cuda"; SEEDS, EP, BS = 5, 8, 512
Q = torch.tensor(D["q"]); TB = D["tab"]; y = np.clip(D["y"], -6, 6).astype("float32"); ft, ex, coin, T = D["fill"], D["exit"], D["coin"], D["T"]; A = D["anchors"]; maj = coin < 5; W = 7 * 1440; print("fills", len(y), "majors", int(maj.sum()), Q.shape, torch.cuda.get_device_name(0), flush=True)
# a fill hits several rungs and clocks at once: weight each coin-hour equally
key = coin * 10 ** 7 + ft // 60; _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); wt = (1 / np.sqrt(cnt[inv])).astype("float32")
rank = lambda v: np.argsort(np.argsort(v)); ic = lambda a, b: float(np.corrcoef(rank(a), rank(b))[0, 1])


class Net(nn.Module):
    def __init__(s, d=128, n=4, h=4, nt=TB.shape[1]):
        super().__init__(); s.inp = nn.Linear(8, d); s.pos = nn.Parameter(torch.randn(1, 97, d) * .02); s.tab = nn.Sequential(nn.Linear(nt, d), nn.GELU(), nn.Linear(d, d)); s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, h, 4 * d, .2, "gelu", batch_first=True, norm_first=True), n); s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1))
    def forward(s, q, t): return s.out(s.enc(torch.cat([s.tab(t)[:, None], s.inp(q)], 1) + s.pos)[:, 0])[:, 0]


for ai, a in enumerate(A):
    hi = A[ai + 1] if ai + 1 < len(A) else 10 ** 12; tr = np.flatnonzero(ex < a - W); te = np.flatnonzero(maj & (T >= a) & (T < hi)); mu, sd = TB[tr].mean(0), TB[tr].std(0) + 1e-6; Z = torch.tensor((TB - mu) / sd).clamp(-8, 8); m0 = float(np.average(y[tr], weights=wt[tr])); Y = torch.tensor(y - m0); Wt = torch.tensor(wt); trm = tr[maj[tr]]
    p_te, p_tr = np.zeros(len(te), "float32"), np.zeros(len(trm), "float32")
    for sd_ in range(SEEDS):
        torch.manual_seed(sd_); rng = np.random.default_rng(100 * ai + sd_); net = Net().to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=.1); steps = EP * math.ceil(len(tr) / BS); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1., (i + 1) / 200) * .5 * (1 + math.cos(math.pi * min(1., i / steps))))
        for e in range(EP):
            net.train(); o = rng.permutation(tr); tot = 0.
            for i in range(0, len(o), BS):
                b = torch.tensor(o[i:i + BS])
                with torch.autocast("cuda", dtype=torch.float16): p = net((Q[b].float() / 4).to(dev), Z[b].to(dev))
                w = Wt[b].to(dev); l = (w * (p.float() - Y[b].to(dev)) ** 2).sum() / w.sum(); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step(); tot += float(l.detach()) * len(b)
        net.eval()
        with torch.no_grad():
            for ix, out in ((te, p_te), (trm, p_tr)):
                for i in range(0, len(ix), 4096): b = torch.tensor(ix[i:i + 4096]); out[i:i + 4096] += net((Q[b].float() / 4).to(dev), Z[b].to(dev)).float().cpu().numpy() / SEEDS
        print(f"   anchor {ai} seed {sd_} train {len(tr)} loss {tot / len(tr):.4f} {time.time() - T0:.0f}s", flush=True)
    g_te, g_tr = np.zeros(len(te)), np.zeros(len(trm))
    for sd_ in range(SEEDS): g = HistGradientBoostingRegressor(max_depth=4, learning_rate=.03, max_iter=300, min_samples_leaf=300, l2_regularization=1., random_state=sd_, early_stopping=False, max_features=.6).fit(TB[tr], y[tr], sample_weight=wt[tr]); g_te += g.predict(TB[te]) / SEEDS; g_tr += g.predict(TB[trm]) / SEEDS
    if ai < 4:  # selection years only
        q = lambda p: [round(float(y[te][(p >= np.quantile(p, i / 5)) & (p <= np.quantile(p, (i + 1) / 5))].mean()), 3) for i in range(5)]; print(f"ANCHOR {ai} majors' fills {len(te)} | rank correlation SEQ {ic(p_te, y[te]):.4f} GBM {ic(g_te, y[te]):.4f} | result by fifth of the forecast, sigma: SEQ {q(p_te)} GBM {q(g_te)} | {time.time() - T0:.0f}s", flush=True)
    np.savez_compressed(f"crash_{ai}.npz", T=T[te], coin=coin[te], clock=D["clock"][te], rung=D["rung"][te], seq=p_te, gbm=g_te.astype("float32"), seq_cut=np.quantile(p_tr, [.2, .8]), gbm_cut=np.quantile(g_tr, [.2, .8]))
print("DONE", f"{time.time() - T0:.0f}s")
