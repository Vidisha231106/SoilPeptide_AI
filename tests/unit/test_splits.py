from __future__ import annotations

import pandas as pd

from src.data.splits import assert_no_overlap, deduplicate_sequences, split_dataset


def test_split_dataset_ratios_and_no_overlap(balanced_dataframe: pd.DataFrame) -> None:
    splits = split_dataset(balanced_dataframe, seed=123)
    assert set(splits.keys()) == {"train", "val", "test"}

    total = len(balanced_dataframe)
    assert len(splits["train"]) > len(splits["val"]) > 0
    assert len(splits["train"]) > len(splits["test"]) > 0
    assert len(splits["train"]) + len(splits["val"]) + len(splits["test"]) == total

    assert_no_overlap(splits)


def test_deduplicate_sequences_removes_duplicates() -> None:
    frame = pd.DataFrame(
        [
            {"record_id": "a", "sequence": "ACDE", "label": 0},
            {"record_id": "b", "sequence": "ACDE", "label": 0},
            {"record_id": "c", "sequence": "LMNP", "label": 1},
        ]
    )

    deduped = deduplicate_sequences(frame)
    assert len(deduped) == 2
