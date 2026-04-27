from __future__ import annotations

from pathlib import Path

import pytest

from src.data.manifest import load_manifest


def test_load_manifest_valid(tmp_path: Path) -> None:
    manifest_file = tmp_path / "manifest.yaml"
    manifest_file.write_text(
        """
version: 1
project: test
samples:
  - class_name: low_soc
    label: 0
    sample_id: A
    source: local
    location: data/raw/low.faa.gz
  - class_name: high_soc
    label: 1
    sample_id: B
    source: local
    location: data/raw/high.faa.gz
""".strip(),
        encoding="utf-8",
    )

    manifest = load_manifest(manifest_file)
    assert manifest.version == 1
    assert len(manifest.samples) == 2
    assert {item.label for item in manifest.samples} == {0, 1}


def test_load_manifest_requires_two_binary_labels(tmp_path: Path) -> None:
    manifest_file = tmp_path / "manifest_invalid.yaml"
    manifest_file.write_text(
        """
version: 1
project: test
samples:
  - class_name: low_soc
    label: 0
    sample_id: A
    source: local
    location: data/raw/low.faa.gz
  - class_name: high_soc
    label: 0
    sample_id: B
    source: local
    location: data/raw/high.faa.gz
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="label 0 and one with label 1"):
        load_manifest(manifest_file)
