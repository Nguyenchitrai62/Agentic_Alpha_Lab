"""ensemble/PLAN.md: crash_final.py with seeds 5-9, the second training of the frozen SEQ model -> crash_seq2.pt. Public market data only."""
import glob, math, time, numpy as np, torch, torch.nn as nn
D = np.load(glob.glob("/kaggle/input/**/crash.npz", recursive=True)[0], allow_pickle=False); T0 = time.time(); dev = "cuda"; SEEDS, EP, BS = 5, 8, 512
Q = torch.tensor(D["q"]); TB = D["tab"]; y = np.clip(D["y"], -6, 6).astype("float32"); ft, ex, coin, T = D["fill"], D["exit"], D["coin"], D["T"]; A = D["anchors"]; maj = coin < 5; W = 7 * 1440; print("fills", len(y), "majors", int(maj.sum()), Q.shape, torch.cuda.get_device_name(0), flush=True)
# a fill hits several rungs and clocks at once: weight each coin-hour equally
key = coin * 10 ** 7 + ft // 60; _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); wt = (1 / np.sqrt(cnt[inv])).astype("float32")
rank = lambda v: np.argsort(np.argsort(v)); ic = lambda a, b: float(np.corrcoef(rank(a), rank(b))[0, 1])


class Net(nn.Module):
    def __init__(s, d=128, n=4, h=4, nt=TB.shape[1]):
        super().__init__(); s.inp = nn.Linear(8, d); s.pos = nn.Parameter(torch.randn(1, 97, d) * .02); s.tab = nn.Sequential(nn.Linear(nt, d), nn.GELU(), nn.Linear(d, d)); s.enc = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, h, 4 * d, .2, "gelu", batch_first=True, norm_first=True), n); s.out = nn.Sequential(nn.LayerNorm(d), nn.Linear(d, 1))
    def forward(s, q, t): return s.out(s.enc(torch.cat([s.tab(t)[:, None], s.inp(q)], 1) + s.pos)[:, 0])[:, 0]


a = int(np.datetime64("2026-09-24T00:00").astype("datetime64[m]").astype(int)); tr = np.flatnonzero(ex < a - W); mu, sd = TB[tr].mean(0), TB[tr].std(0) + 1e-6; Z = torch.tensor((TB - mu) / sd).clamp(-8, 8); m0 = float(np.average(y[tr], weights=wt[tr])); Y = torch.tensor(y - m0); Wt = torch.tensor(wt); trm = tr[maj[tr]]; p_tr = np.zeros(len(trm), "float32"); states = []
for sd_ in range(SEEDS):
    torch.manual_seed(sd_ + 5); rng = np.random.default_rng(905 + sd_); net = Net().to(dev); opt = torch.optim.AdamW(net.parameters(), 3e-4, weight_decay=.1); steps = EP * math.ceil(len(tr) / BS); sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1., (i + 1) / 200) * .5 * (1 + math.cos(math.pi * min(1., i / steps))))
    for e in range(EP):
        net.train(); o = rng.permutation(tr); tot = 0.
        for i in range(0, len(o), BS):
            b = torch.tensor(o[i:i + BS])
            with torch.autocast("cuda", dtype=torch.float16): p = net((Q[b].float() / 4).to(dev), Z[b].to(dev))
            w = Wt[b].to(dev); l = (w * (p.float() - Y[b].to(dev)) ** 2).sum() / w.sum(); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); sch.step(); tot += float(l.detach()) * len(b)
    net.eval()
    with torch.no_grad():
        for i in range(0, len(trm), 4096): b = torch.tensor(trm[i:i + 4096]); p_tr[i:i + 4096] += net((Q[b].float() / 4).to(dev), Z[b].to(dev)).float().cpu().numpy() / SEEDS
    states.append({k: v.cpu() for k, v in net.state_dict().items()}); print(f"seed {sd_} train {len(tr)} loss {tot / len(tr):.4f} {time.time() - T0:.0f}s", flush=True)
b = trm[:512]; torch.save(dict(states=states, mu=torch.tensor(mu), sd=torch.tensor(sd), cut=[float(v) for v in np.quantile(p_tr, [.2, .8])], train_rows=len(tr), last_exit=int(ex[tr].max()), anchor=a, check_rows=torch.tensor(b), check_pred=torch.tensor(p_tr[:512])), "crash_seq2.pt"); print("last training exit", np.datetime64(int(ex[tr].max()), "m"), "cuts", np.quantile(p_tr, [.2, .8])); print("DONE", f"{time.time() - T0:.0f}s")
