from __future__ import annotations

from hashlib import sha256

import pandas as pd
from sklearn.model_selection import train_test_split


def deduplicate_sequences(data_frame: pd.DataFrame) -> pd.DataFrame:
    if data_frame.empty:
        return data_frame.copy()

    deduped = data_frame.copy()
    deduped["sequence_hash"] = deduped["sequence"].map(
        lambda seq: sha256(str(seq).encode("utf-8")).hexdigest()
    )
    deduped = deduped.drop_duplicates(subset=["sequence_hash"]).drop(columns=["sequence_hash"])
    return deduped.reset_index(drop=True)


def split_dataset(
    data_frame: pd.DataFrame,
    seed: int = 42,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    deduplicate: bool = True,
) -> dict[str, pd.DataFrame]:
    if round(train_ratio + val_ratio + test_ratio, 6) != 1.0:
        raise ValueError("train_ratio + val_ratio + test_ratio must equal 1.0")
    if data_frame.empty:
        return {"train": data_frame.copy(), "val": data_frame.copy(), "test": data_frame.copy()}

    working = deduplicate_sequences(data_frame) if deduplicate else data_frame.copy()
    working = working.sample(frac=1.0, random_state=seed).reset_index(drop=True)

    def _fallback_split(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
        total = len(frame)
        if total == 0:
            return {"train": frame.copy(), "val": frame.copy(), "test": frame.copy()}

        train_end = int(total * train_ratio)
        val_end = train_end + int(total * val_ratio)

        if total >= 2 and train_end == 0:
            train_end = 1
        if total >= 3 and val_end <= train_end:
            val_end = train_end + 1

        train_end = min(train_end, total)
        val_end = min(val_end, total)

        train_df = frame.iloc[:train_end]
        val_df = frame.iloc[train_end:val_end]
        test_df = frame.iloc[val_end:]

        return {
            "train": train_df.reset_index(drop=True),
            "val": val_df.reset_index(drop=True),
            "test": test_df.reset_index(drop=True),
        }

    label_counts = working["label"].value_counts().to_dict()
    can_stratify = bool(label_counts) and min(label_counts.values()) >= 2 and len(working) >= 6

    if not can_stratify:
        return _fallback_split(working)

    try:
        train_df, temp_df = train_test_split(
            working,
            test_size=(1.0 - train_ratio),
            stratify=working["label"],
            random_state=seed,
        )

        relative_test = test_ratio / (val_ratio + test_ratio)

        temp_label_counts = temp_df["label"].value_counts().to_dict()
        temp_can_stratify = bool(temp_label_counts) and min(temp_label_counts.values()) >= 2 and len(temp_df) >= 4

        if temp_can_stratify:
            val_df, test_df = train_test_split(
                temp_df,
                test_size=relative_test,
                stratify=temp_df["label"],
                random_state=seed,
            )
        else:
            split_index = int(len(temp_df) * (1.0 - relative_test))
            split_index = min(max(split_index, 0), len(temp_df))
            val_df = temp_df.iloc[:split_index]
            test_df = temp_df.iloc[split_index:]
    except ValueError:
        return _fallback_split(working)

    return {
        "train": train_df.reset_index(drop=True),
        "val": val_df.reset_index(drop=True),
        "test": test_df.reset_index(drop=True),
    }


def assert_no_overlap(splits: dict[str, pd.DataFrame]) -> None:
    keys = tuple(splits.keys())
    seq_sets = {name: set(frame["sequence"].tolist()) for name, frame in splits.items()}
    for i, left in enumerate(keys):
        for right in keys[i + 1 :]:
            overlap = seq_sets[left].intersection(seq_sets[right])
            if overlap:
                raise ValueError(f"Data leakage detected between '{left}' and '{right}' splits")


def class_distribution(data_frame: pd.DataFrame) -> dict[int, int]:
    if data_frame.empty:
        return {}
    counts = data_frame["label"].value_counts().sort_index().to_dict()
    return {int(key): int(value) for key, value in counts.items()}
