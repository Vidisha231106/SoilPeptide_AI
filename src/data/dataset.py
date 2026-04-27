from __future__ import annotations

from typing import Any, Sequence


try:
    import torch
    from torch.utils.data import DataLoader, Dataset
except ImportError:  # pragma: no cover
    torch = None
    DataLoader = None
    Dataset = object


class SoilMetagenomicDataset(Dataset):  # type: ignore[misc]
    def __init__(
        self,
        sequences: Sequence[str],
        labels: Sequence[int],
        tokenizer: Any,
        max_length: int = 128,
    ) -> None:
        if torch is None:
            raise ImportError("torch is required for SoilMetagenomicDataset")
        if max_length != 128:
            raise ValueError("max_length is fixed at 128 for this project")
        if len(sequences) != len(labels):
            raise ValueError("sequences and labels must be the same length")

        self.sequences = list(sequences)
        self.labels = list(labels)
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.sequences)

    def __getitem__(self, index: int) -> dict[str, Any]:
        sequence = str(self.sequences[index])
        label = int(self.labels[index])

        encoding = self.tokenizer(
            sequence,
            add_special_tokens=True,
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_attention_mask=True,
            return_tensors="pt",
        )

        return {
            "input_ids": encoding["input_ids"].flatten(),
            "attention_mask": encoding["attention_mask"].flatten(),
            "labels": torch.tensor(label, dtype=torch.long),
        }


def create_data_loader(dataset: SoilMetagenomicDataset, batch_size: int, shuffle: bool) -> Any:
    if DataLoader is None:
        raise ImportError("torch is required for DataLoader support")
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=0)
