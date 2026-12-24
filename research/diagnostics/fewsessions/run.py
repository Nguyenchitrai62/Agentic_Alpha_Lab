"""PLAN.md. run.py run dev|last <clock> | score dev|last | unseen"""
import torch  # noqa: F401
import gc, pickle, sys, time, types
from pathlib import Path
import numpy as np, pandas as pd
H = Path(__file__).resolve().parent; ROOT = H.parents[2]; SRC = ROOT / "research/diagnostics/manual4c/run.py"; C = types.ModuleType("m4c"); C.__file__ = str(SRC); t = SRC.read_text(encoding="utf-8")
def r(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a); t = t.replace(a, b)
r('pipe, half = ROWS[row];', 'pipe, half = ROWS[row][:2]; ev_n, off = ROWS[row][2:] if len(ROWS[row]) > 2 else (0, 0);')
r('trade = dict(trade, policy=lambda i, a, st: ("wait" if st["pos"] == 0 else "hold") if hours[i] == night else pol(i, a, st));', '''
    closed = (hours == night) if not ev_n else (np.arange(len(idx)) % ev_n != off)
    if ev_n: X = B.to_numpy(float) * (nb if isinstance(nb, np.ndarray) else 1.); X[closed] = np.nan; B, nb = pd.DataFrame(X, B.index, B.columns).ffill().fillna(0.), 1.; trade = dict(trade, n_valid=ev_n, be_k=1e9)
    trade = dict(trade, policy=lambda i, a, st: ("wait" if st["pos"] == 0 else "hold") if closed[i] else pol(i, a, st));''')
r('0. if hours[i] == night else 1.', '0. if closed[i] else 1.')
exec(compile(t, str(SRC), "exec"), C.__dict__)
KIND = {"T12": ("v315", 1., 3), "T24": ("v315", 1., 6), "H12": ("v367", .5, 3), "H24": ("v367", .5, 6)}; C.ROWS = {"M1": ("v315", 1.), "M5h": ("v367", .5)} | {f"{k}_{o}": (*v, o) for k, v in KIND.items() for o in range(v[2])}
KEYS = [k + "#x" for k in C.ROWS]


def main(stage, k): (H / f"runs_{stage}_{k}.pkl").write_bytes(pickle.dumps(C.run_shift(int(k), KEYS, stage == "last")))


def score(stage):
    rm = C.R._load("rm_f", ROOT / "research/diagnostics/r2_decompose5/reset_metric.py"); ys = range(4) if stage == "dev" else [4]; wk = 365 * len(ys) / 7; T = {}
    for k in range(4):
        for n, x in pickle.loads((H / f"runs_{stage}_{k}.pkl").read_bytes()).items():
            y = [rm.year_reset({q: {n: x} for q in range(4)}, n, i) for i in ys]; r_ = [q["R"] for q in y]; T.setdefault(n.split("_")[0].split("#")[0], []).append([100 * (np.prod([1 + v / 100 for v in r_]) ** (1 / len(r_)) - 1), min(r_), max(q["DD"] for q in y), x["fills"] / wk, x["dips"] / wk] + r_)
    for n, v in T.items(): v = np.array(v); m = v.mean(0); print(f"{n:4s} accounts {len(v):2d} mean {m[0]:.2f} worst year {m[1]:.2f} DD {m[2]:.1f} mean/DD {m[0] / m[2]:.3f} | years {m[5:].round(2).tolist()} | accounts: mean {v[:, 0].min():.2f}..{v[:, 0].max():.2f}, DD up to {v[:, 2].max():.1f} | trend / dip fills a week {m[3]:.1f} / {m[4]:.1f}")


if __name__ == "__main__": C.unseen(*sys.argv[2:4]) if sys.argv[1] == "unseen" else main(*sys.argv[2:4]) if sys.argv[1] == "run" else score(sys.argv[2])
