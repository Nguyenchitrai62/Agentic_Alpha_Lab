"""Run a heavy local command gently: one thread, low priority, paused while the laptop is hot (two hard power-offs on 2026-12-24 under load).
  python scripts/cool_run.py [--max 84] [--resume 74] -- python -u research/...py args"""
import ctypes
import os
import subprocess
import sys
import time


def temp() -> float | None:
    """Hottest ACPI thermal zone in Celsius (Windows performance counter), None when not readable."""
    try:
        r = subprocess.run(["typeperf", "-sc", "1", r"\Thermal Zone Information(*)\Temperature"], capture_output=True, text=True, timeout=20)
        row = [x for x in r.stdout.splitlines() if x.startswith('"') and "Thermal" not in x][-1]
        return max(float(v.strip('"')) for v in row.split(",")[1:]) - 273
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def freeze(p, on):
    """Suspend / resume the child (one process: the venv launcher is bypassed below)."""
    f = ctypes.windll.ntdll.NtSuspendProcess if on else ctypes.windll.ntdll.NtResumeProcess
    f(ctypes.c_void_p(int(p._handle)))


def main() -> int:
    a = sys.argv[1:]
    cmd = a[a.index("--") + 1:]
    opt = a[:a.index("--")]
    hot, cool = (float(opt[opt.index(k) + 1]) if k in opt else d for k, d in (("--max", 84.0), ("--resume", 74.0)))
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")
    if cmd[0].lower().endswith(("python.exe", "python")) and sys.prefix != sys.base_prefix:
        env["__PYVENV_LAUNCHER__"], cmd[0] = sys.executable, sys._base_executable
    p = subprocess.Popen(cmd, env=env, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
    peak, paused = 0.0, 0.0
    while p.poll() is None:
        t = temp()
        peak = max(peak, t or 0)
        if t is not None and t >= hot:
            freeze(p, True)
            t0 = time.time()
            while (temp() or 0) > cool and time.time() - t0 < 600:
                time.sleep(5)
            freeze(p, False)
            paused += time.time() - t0
        time.sleep(4)
    print(f"[cool_run] peak {peak:.0f} C, paused {paused:.0f} s, exit {p.returncode}", file=sys.stderr)
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
