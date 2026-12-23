"""Paper evidence restarts after an outage: months with the machine off are not evidence (2026-10-12 .. 12-23 would have counted as 73 days)."""
from datetime import timedelta
from statistics import median

MAX_GAP = timedelta(days=2)


def after_outage(pts: list) -> list:
    """Equity points [(datetime, equity)] after the last hole longer than MAX_GAP (and than 24 x the usual spacing, for sparse curves)."""
    if len(pts) < 3:
        return pts
    d = [b[0] - a[0] for a, b in zip(pts, pts[1:])]
    lim = max(MAX_GAP, 24 * median(d))
    cut = max((i + 1 for i, x in enumerate(d) if x > lim), default=0)
    return pts[cut:]
