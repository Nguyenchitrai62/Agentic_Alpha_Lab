"""The share of the market-state model in the prospective scorer (research/diagnostics/oos_20261224/score.py: follow)."""
from pathlib import Path


def _follow():
    src = (Path(__file__).resolve().parents[1] / "research/diagnostics/oos_20261224/score.py").read_text(encoding="utf-8")
    ns = {}
    exec(src[src.index("def follow("):].split("\n\n\n")[0], ns)
    return ns["follow"]


def _state(pos=1, sgn=1, tg=0.10, w=0.10, valid=("hold", "add", "reduce", "close")):
    return dict(pos=pos, sgn=sgn, tg=tg, w=w, valid=valid)


def test_follow_moves_only_on_gaps_above_the_band():
    pol = _follow()(lambda i, a, st: "old")
    assert pol(0, 0, _state(tg=0.11)) == "hold"
    assert abs(pol(0, 0, _state(tg=0.20))["add"] - 0.10) < 1e-12
    assert abs(pol(0, 0, _state(tg=0.05))["reduce"] - 0.5) < 1e-12
    assert pol(0, 0, _state(sgn=-1)) == "old" and pol(0, 0, _state(pos=0)) == "old"  # turns and entries stay with the old rules


def test_a_zero_share_means_out():
    pol = _follow()(lambda i, a, st: "open", share=lambda i, a: 0.0)
    assert pol(0, 0, _state(pos=0)) == "wait"
    assert pol(0, 0, _state()) == "close"
    assert pol(0, 0, _state(valid=("hold",))) == "hold"  # an order is still resting
