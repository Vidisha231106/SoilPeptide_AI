from __future__ import annotations

import pytest

from src.data.fasta_loader import extract_safe_subset


def test_extract_safe_subset_applies_cap_and_truncation(fasta_factory) -> None:
    records = [(f"rec_{idx}", "ACDEFGHIKLMNPQRSTVWY" * 8) for idx in range(10)]
    path = fasta_factory("valid.faa.gz", records)

    frame, stats = extract_safe_subset(path, label=1, max_records=5)
    assert len(frame) == 5
    assert set(frame["label"].tolist()) == {1}
    assert max(len(item) for item in frame["sequence"].tolist()) == 128
    assert stats.kept == 5
    assert stats.truncated == 5


def test_extract_safe_subset_skips_invalid_sequences(fasta_factory) -> None:
    records = [
        ("ok_1", "ACDEFGHIK"),
        ("bad_1", "ACDE123"),
        ("ok_2", "LMNPQRSTV"),
    ]
    path = fasta_factory("invalid_mix.faa.gz", records)
    frame, stats = extract_safe_subset(path, label=0, max_records=10)
    assert len(frame) == 2
    assert stats.invalid == 1


def test_extract_safe_subset_raises_on_invalid_when_policy_raise(fasta_factory) -> None:
    records = [("bad", "AX1")]
    path = fasta_factory("invalid_raise.faa.gz", records)
    with pytest.raises(ValueError, match="Invalid amino acid sequence"):
        extract_safe_subset(path, label=0, invalid_policy="raise")


def test_malformed_fasta_raises(fasta_factory) -> None:
    path = fasta_factory("malformed.faa.gz", [(None, "ACDEFG")])
    with pytest.raises(ValueError, match="Malformed FASTA"):
        extract_safe_subset(path, label=0)
