from __future__ import annotations

from pathlib import Path

from src.utils.env_checks import check_cache_writable, check_python_version, run_preflight


def test_python_version_check_passes() -> None:
    ok, message = check_python_version((3, 10))
    assert ok
    assert "Python" in message


def test_cache_writable(tmp_path: Path) -> None:
    ok, message = check_cache_writable(tmp_path / "cache")
    assert ok
    assert "writable" in message


def test_run_preflight_reports_ok(tmp_path: Path) -> None:
    report = run_preflight(min_free_gb=0.0001, cache_dir=tmp_path / "cache", work_path=tmp_path)
    assert set(report.keys()) >= {"python", "disk", "cache", "cuda", "ok"}
    assert report["python"]["ok"]
    assert report["cache"]["ok"]
