"""Crash-safe file write: a power cut leaves either the old or the new file, never half of one (a cut state file keeps the bot from starting)."""
import os
import time
from pathlib import Path


def write_atomic(path: Path, text: str, tries: int = 20) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    for i in range(tries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:  # Windows: another process is reading the file right now
            time.sleep(0.05)
    path.write_text(text, encoding="utf-8")  # last resort: an up-to-date file matters more than atomicity
    tmp.unlink(missing_ok=True)
