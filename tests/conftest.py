from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd
import pytest


AA = "ACDEFGHIKLMNPQRSTVWY"


def _make_sequence(seed: int, length: int = 48) -> str:
    base = "".join(AA[(seed + idx) % len(AA)] for idx in range(length))
    suffix_char = AA[seed % len(AA)]
    suffix = suffix_char * ((seed % 7) + 1)
    return base + suffix


@pytest.fixture
def fasta_factory(tmp_path: Path):
    def _write(name: str, records: list[tuple[str | None, str]]) -> Path:
        path = tmp_path / name
        with gzip.open(path, "wt", encoding="utf-8") as handle:
            for header, sequence in records:
                if header is not None:
                    handle.write(f">{header}\n")
                handle.write(f"{sequence}\n")
        return path

    return _write


@pytest.fixture
def balanced_dataframe() -> pd.DataFrame:
    rows = []
    for idx in range(80):
        label = idx % 2
        rows.append({"record_id": f"r{idx}", "sequence": _make_sequence(idx), "label": label})
    return pd.DataFrame(rows)
