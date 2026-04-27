from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data.fasta_loader import combine_and_shuffle, extract_safe_subset
from src.data.splits import assert_no_overlap, split_dataset


def test_subset_build_and_split_pipeline(fasta_factory, tmp_path: Path) -> None:
    low_records = [
        (f"low_{idx}", ("ACDEFGHIKLMNPQRSTVWY" * 2) + ("A" * (idx + 1)))
        for idx in range(30)
    ]
    high_records = [
        (f"high_{idx}", ("TVWYACDEFGHIKLMNPQRS" * 2) + ("T" * (idx + 1)))
        for idx in range(30)
    ]

    low_path = fasta_factory("low.faa.gz", low_records)
    high_path = fasta_factory("high.faa.gz", high_records)

    low_df, low_stats = extract_safe_subset(low_path, label=0, max_records=20)
    high_df, high_stats = extract_safe_subset(high_path, label=1, max_records=20)

    assert low_stats.kept == 20
    assert high_stats.kept == 20

    merged = combine_and_shuffle([low_df, high_df], seed=7)
    assert len(merged) == 40
    merged_path = tmp_path / "subset.csv"
    merged.to_csv(merged_path, index=False)

    loaded = pd.read_csv(merged_path)
    splits = split_dataset(loaded, seed=7)
    assert_no_overlap(splits)
    assert len(splits["train"]) + len(splits["val"]) + len(splits["test"]) == 40
