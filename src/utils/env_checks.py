from __future__ import annotations

from pathlib import Path
import shutil
import sys
from typing import Any


def check_python_version(min_version: tuple[int, int] = (3, 10)) -> tuple[bool, str]:
    current = sys.version_info
    ok = (current.major, current.minor) >= min_version
    message = f"Python {current.major}.{current.minor}.{current.micro}"
    if not ok:
        message += f" is below required {min_version[0]}.{min_version[1]}"
    return ok, message


def free_disk_gb(path: str | Path) -> float:
    target = Path(path)
    if not target.exists():
        target = target.parent
    usage = shutil.disk_usage(str(target))
    return usage.free / (1024**3)


def check_disk_space(path: str | Path, min_free_gb: float) -> tuple[bool, str]:
    free_gb = free_disk_gb(path)
    ok = free_gb >= min_free_gb
    return ok, f"Free disk: {free_gb:.2f} GB (required >= {min_free_gb:.2f} GB)"


def check_cache_writable(cache_dir: str | Path) -> tuple[bool, str]:
    target = Path(cache_dir)
    target.mkdir(parents=True, exist_ok=True)
    probe_file = target / ".write_test"
    try:
        probe_file.write_text("ok", encoding="utf-8")
        probe_file.unlink(missing_ok=True)
        return True, f"Cache directory writable: {target}"
    except Exception as exc:
        return False, f"Cache directory not writable: {target} ({exc})"


def detect_cuda_available() -> tuple[bool, str]:
    try:
        import torch

        available = bool(torch.cuda.is_available())
        return available, f"CUDA available: {available}"
    except Exception:
        return False, "CUDA unavailable (torch not installed or no CUDA runtime)"


def run_preflight(
    min_free_gb: float,
    cache_dir: str | Path,
    work_path: str | Path = ".",
) -> dict[str, Any]:
    py_ok, py_msg = check_python_version()
    disk_ok, disk_msg = check_disk_space(work_path, min_free_gb=min_free_gb)
    cache_ok, cache_msg = check_cache_writable(cache_dir)
    cuda_available, cuda_msg = detect_cuda_available()

    report: dict[str, Any] = {
        "python": {"ok": py_ok, "message": py_msg},
        "disk": {"ok": disk_ok, "message": disk_msg},
        "cache": {"ok": cache_ok, "message": cache_msg},
        "cuda": {"ok": True, "message": cuda_msg, "available": cuda_available},
    }
    report["ok"] = bool(py_ok and disk_ok and cache_ok)
    return report
