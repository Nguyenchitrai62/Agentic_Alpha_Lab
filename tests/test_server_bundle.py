import importlib.util
import sqlite3
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
s = importlib.util.spec_from_file_location("bundle", ROOT / "scripts/make_server_bundle.py")
b = importlib.util.module_from_spec(s)
s.loader.exec_module(b)


def fill(root):
    for pat in b.NEED:
        p = root / pat.replace("*", "x")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("1")
    (root / ".env").write_text("SECRET=1")
    (root / b.DB).parent.mkdir(parents=True)
    c = sqlite3.connect(root / b.DB)
    c.execute("create table t(x)")
    c.commit()
    c.close()


def test_bundle_has_everything_needed_and_no_secrets(tmp_path):
    fill(tmp_path)
    assert b.main(["--root", str(tmp_path)]) == 0
    names = zipfile.ZipFile(tmp_path / "artifacts/server_bundle.zip").namelist()
    assert b.DB in names and len(names) == len(b.NEED) + 1 and not any(".env" in n for n in names)


def test_missing_input_is_an_error(tmp_path):
    fill(tmp_path)
    (tmp_path / "data/raw/deribit_opt_20260926/BTC_options_4h.parquet").unlink()
    with pytest.raises(SystemExit, match="deribit"):
        b.main(["--root", str(tmp_path)])


def test_live_source_code_is_not_ignored_by_git():
    """`models/` in .gitignore also hid src/agentic_alpha_lab/models/*.py: the pushed repository could not run (2026-12-24)."""
    import subprocess
    r = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--", "src/*.py", "scripts/*.py", "backend/*.py", "bot/*.py"],
                       cwd=ROOT, capture_output=True, text=True)
    assert [x for x in r.stdout.splitlines() if "__pycache__" not in x] == []
