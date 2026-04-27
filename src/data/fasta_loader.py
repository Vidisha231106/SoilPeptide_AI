from __future__ import annotations

from dataclasses import dataclass
import gzip
from pathlib import Path
from typing import Iterator

import pandas as pd


STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")
AMBIGUOUS_AA = set("XBZJUO")


@dataclass(frozen=True)
class ExtractionStats:
    total_seen: int
    kept: int
    invalid: int
    truncated: int


def _allowed_amino_acids(allow_ambiguous: bool) -> set[str]:
    if allow_ambiguous:
        return STANDARD_AA.union(AMBIGUOUS_AA)
    return set(STANDARD_AA)


def normalize_sequence(sequence: str) -> str:
    return "".join(sequence.upper().split())


def is_valid_sequence(sequence: str, allow_ambiguous: bool = False) -> bool:
    if not sequence:
        return False
    allowed = _allowed_amino_acids(allow_ambiguous)
    return all(char in allowed for char in sequence)


def stream_fasta_gz(path: str | Path) -> Iterator[tuple[str, str]]:
    fasta_path = Path(path)
    with gzip.open(fasta_path, "rt", encoding="utf-8") as handle:
        header: str | None = None
        chunks: list[str] = []
        for line_number, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue

            if line.startswith(">"):
                if header is not None:
                    yield header, "".join(chunks)
                header = line[1:].strip() or f"unnamed_{line_number}"
                chunks = []
                continue

            if header is None:
                raise ValueError(
                    f"Malformed FASTA in {fasta_path}: sequence data before first header"
                )

            chunks.append(line)

        if header is not None:
            yield header, "".join(chunks)


def extract_safe_subset(
    fasta_gz_path: str | Path,
    label: int,
    max_records: int = 10000,
    max_length: int = 128,
    allow_ambiguous: bool = False,
    invalid_policy: str = "skip",
) -> tuple[pd.DataFrame, ExtractionStats]:
    if max_length != 128:
        raise ValueError("max_length is fixed at 128 for this laptop-safe implementation")
    if invalid_policy not in {"skip", "raise"}:
        raise ValueError("invalid_policy must be either 'skip' or 'raise'")

    rows: list[dict[str, object]] = []
    total_seen = 0
    invalid_count = 0
    truncated_count = 0

    for record_id, sequence in stream_fasta_gz(fasta_gz_path):
        if len(rows) >= max_records:
            break

        total_seen += 1
        normalized = normalize_sequence(sequence)
        if not is_valid_sequence(normalized, allow_ambiguous=allow_ambiguous):
            invalid_count += 1
            if invalid_policy == "raise":
                raise ValueError(f"Invalid amino acid sequence in record: {record_id}")
            continue

        if len(normalized) > max_length:
            truncated_count += 1

        rows.append(
            {
                "record_id": record_id,
                "sequence": normalized[:max_length],
                "label": int(label),
            }
        )

    data_frame = pd.DataFrame(rows, columns=["record_id", "sequence", "label"])
    stats = ExtractionStats(
        total_seen=total_seen,
        kept=len(rows),
        invalid=invalid_count,
        truncated=truncated_count,
    )
    return data_frame, stats


def combine_and_shuffle(
    data_frames: list[pd.DataFrame],
    seed: int = 42,
) -> pd.DataFrame:
    if not data_frames:
        return pd.DataFrame(columns=["record_id", "sequence", "label"])
    combined = pd.concat(data_frames, ignore_index=True)
    return combined.sample(frac=1.0, random_state=seed).reset_index(drop=True)
