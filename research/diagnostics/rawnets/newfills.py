"""PLAN.md, unseen days: majors' fills after the training data, built by data_crash.py's own code, scored by the frozen SEQ model. newfills.py build <end> | score"""
import torch  # noqa: F401
import sys
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; R = H.parents[2]; OUT = R / "artifacts/kaggle_crash/new"; OUT.mkdir(parents=True, exist_ok=True)


def build(end):
    s = (H / "data_crash.py").read_text(encoding="utf-8")
    def r(a, b):
        nonlocal s
        assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    r('G = pd.date_range(U("2020-01-01"), U("2026-09-24"), freq="1min", inclusive="left")', f'G = pd.date_range(U("2025-09-01"), U("{end}"), freq="1min", inclusive="left")')  # 13 months: sigma 60 days + its 180-day median, as in training
    r("    for f in files(s):\n        if int(f.stem[-4:]) < 2020: continue\n", '    for f in [x for x in files(s) if int(x.stem[-4:]) >= 2025] + [R / f"data/raw/{d}/{s}_1m.parquet" for d in ("binance_klines_older", "binance_klines_cache")]:\n')
    r('names = list(MAJ) + sorted({re.sub(r"_1m_20.*", "", Path(f).name) for d in D[2:] for f in glob.glob(str(d / "*_1m_20*.parquet"))} - set(MAJ))', "names = list(MAJ)")
    r("if j < 400 or", 'if G[i] < U("2026-08-20") or'); r('O = R / "artifacts/kaggle_crash/data"', 'O = R / "artifacts/kaggle_crash/new"'); exec(compile(s, "data_crash_new", "exec"), {"__file__": str(H / "data_crash.py"), "__name__": "new"})


def model():
    s = (H / "crash_final.py").read_text(encoding="utf-8"); a, b = s.index("class Net("), s.index("a = int("); ns = dict(torch=torch, nn=torch.nn, TB=np.zeros((1, 15))); exec(s[a:b], ns); M = torch.load(R / "models/frozen/crash_seq_20261224.pt", map_location="cpu", weights_only=True); nets = []
    for st in M["states"]: n = ns["Net"](); n.load_state_dict(st); nets.append(n.eval())
    def f(q, tab):
        Z = ((torch.tensor(np.asarray(tab, "float32")) - M["mu"]) / M["sd"]).clamp(-8, 8); X = torch.tensor(np.asarray(q)).float() / 4
        with torch.no_grad(): return torch.cat([sum(n(X[i:i + 512], Z[i:i + 512]) for n in nets) / len(nets) for i in range(0, len(X), 512)]).numpy()
    return f, M


def score():
    f, M = model()
    if not (R / "artifacts/kaggle_crash/data/crash.npz").exists(): raise SystemExit("training fills missing: the parity check cannot run")
    D = dict(np.load(R / "artifacts/kaggle_crash/data/crash.npz")); c = M["check_rows"].numpy(); print("frozen model against Kaggle, largest difference", float(np.abs(f(D["q"][c], D["tab"][c]) - M["check_pred"].numpy()).max()), "| last training exit", np.datetime64(M["last_exit"], "m"), "cuts", np.round(M["cut"], 3))
    N = dict(np.load(OUT / "crash.npz")); names = [str(x) for x in N["names"]]; key = lambda d, m: {(int(t), int(c), int(k), int(g)): i for i, (t, c, k, g) in enumerate(zip(d["T"][m], d["coin"][m], d["clock"][m], d["rung"][m]))}; old = (D["coin"] < 5) & (D["T"] >= int(pd.Timestamp("2026-08-20", tz="UTC").timestamp()) // 60); A, B = key(D, old), key(N, np.ones(len(N["y"]), bool)); both = [k for k in A if k in B]; oi = np.flatnonzero(old)
    da = [np.abs(D["q"][oi[A[k]]].astype("float32") - N["q"][B[k]].astype("float32")).max() for k in both]; dt = [np.abs(D["tab"][oi[A[k]]] - N["tab"][B[k]]).max() for k in both]; print("same fills built twice:", len(both), "of", len(A), "| largest difference in the minutes", round(float(max(da)), 3), "in the table", round(float(max(dt)), 4))
    p = f(N["q"], N["tab"]); lo, hi = M["cut"]; d = pd.DataFrame({"T": pd.to_datetime(N["T"] * 60, unit="s", utc=True), "sym": [names[c] for c in N["coin"]], "clock": N["clock"], "rung": N["rung"], "pred": p, "mult": np.where(p >= hi, 1.5, np.where(p <= lo, .5, 1.)), "y": N["y"]}); d.to_parquet(OUT / "mult.parquet"); w = d[(d["T"] >= "2026-10-09") & (d["T"] < "2026-12-23")]
    if len(w): print("unseen fills", len(w), "| rank correlation", round(float(w[["pred", "y"]].corr(method="spearman").iloc[0, 1]), 3), "| mean result in sigma by size", w.groupby("mult").y.agg(["size", "mean"]).round(3).to_dict("index"))


if __name__ == "__main__": build(sys.argv[2]) if sys.argv[1] == "build" else score()
