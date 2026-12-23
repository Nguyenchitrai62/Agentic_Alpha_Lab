"""Pack what the live system needs besides the git repository, to run it on another (always-on) machine.  See docs/MAY_24_7_VI.md

The repository holds code only; models, data stores, the web database and the paper books stay local. This writes ONE zip (about 150 MB instead
of the 18 GB of research data) to unpack over a fresh `git clone`. The list was found by running a full cycle, a fresh model row, the bot, the
carry ledger and prospective_g2.py in an isolated clone (2026-12-24). The local .env (secrets) is never packed: copy it by hand.
  python scripts/make_server_bundle.py [--out FILE.zip] [--with-replays]     # --with-replays: + 1.1 GB, only to rebuild the 5-year charts
Contains the web database (user e-mails, sessions): keep the file private and delete it after the move.
"""
import argparse
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AS, ER = "artifacts/research/advisor_shadow", "artifacts/research/engine_real"
NEED = [
    "models/frozen/*",
    "data/raw/aggflow_20260928/*_flow_4h.parquet", "data/raw/aggflow_20260928/*.json",
    "data/raw/aggflow_20260928_orders/*_flow_4h.parquet", "data/raw/aggflow_20260928_orders/*.json",
    "data/raw/binance_klines_cache/*.parquet", "data/raw/deribit_opt_20260926/BTC_options_4h.parquet",
    "data/raw/coinbase_20260925/BTC-USD_1h.parquet", "data/raw/coinbase_20260925/ETH-USD_1h.parquet",
    "data/raw/spot_majors_20260925/BTCUSDT_spot_4h*.parquet", "data/raw/spot_majors_20260925/ETHUSDT_spot_4h*.parquet",
    f"{ER}/*_m0.parquet", f"{ER}/member_*.parquet", f"{ER}/members_*.parquet", f"{ER}/books_v154.parquet", f"{ER}/opens_v154.parquet",
    "artifacts/research/v376/v376_mix_series.json", f"{AS}/shadow.jsonl", f"{AS}/trade_plan_v3*.json", f"{AS}/trade_plan_v295.json",
    f"{AS}/paper_corrections.json", f"{AS}/tournament.json", f"{AS}/portfolio_v1.json",
]
OPTIONAL = [f"{AS}/prospective_*.json", f"{AS}/dip_sleeve_forward.json", f"{AS}/forward_*.json", "research/diagnostics/oc_bookoos/results.json",
            "artifacts/bot/paper*/state.json", "artifacts/bot/paper*/exchange.json", "artifacts/bot/paper*/actions.jsonl"]
REPLAYS = ["data/raw/majors_intraday_20260924/*.parquet", "data/raw/btc_intraday_20260924/*.parquet"]
DB = "artifacts/web/app.db"


def collect(root: Path, replays=False) -> list:
    out = []
    for pats, must in ((NEED, True), (OPTIONAL, False), (REPLAYS if replays else [], True)):
        for pat in pats:
            hit = [p for p in sorted(root.glob(pat)) if p.is_file()]
            if must and not hit:
                raise SystemExit(f"missing: {pat}")
            out += hit
    out = list(dict.fromkeys(out))
    assert not any(p.name.startswith(".env") for p in out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--with-replays", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    out = Path(a.out) if a.out else root / "artifacts/server_bundle.zip"
    files = collect(root, a.with_replays)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for p in files:
            z.write(p, p.relative_to(root).as_posix())
        copy = Path(tmp) / "app.db"  # consistent copy although the backend is writing
        src, dst = sqlite3.connect(f"file:{(root / DB).as_posix()}?mode=ro", uri=True), sqlite3.connect(copy)
        src.backup(dst)
        dst.close()
        src.close()
        z.write(copy, DB)
    print(f"{out}: {len(files) + 1} files, {out.stat().st_size / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
