from __future__ import annotations

from pathlib import Path

from src.data.fasta_loader import extract_safe_subset
from src.utils.env_checks import run_preflight


def test_preflight_smoke(tmp_path: Path) -> None:
    report = run_preflight(min_free_gb=0.0001, cache_dir=tmp_path / "cache", work_path=tmp_path)
    assert report["ok"]


def test_extraction_smoke(fasta_factory) -> None:
    path = fasta_factory(
        "smoke.faa.gz",
        [
            ("r1", "ACDEFGHIKLMNPQRSTVWY"),
            ("r2", "TVWYACDEFGHIKLMNPQRS"),
        ],
    )
    frame, stats = extract_safe_subset(path, label=1, max_records=2)
    assert len(frame) == 2
    assert stats.kept == 2
