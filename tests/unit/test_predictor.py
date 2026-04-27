from __future__ import annotations

import pytest

from src.inference.predictor import validate_sequence_input


def test_validate_sequence_input_accepts_valid_sequence() -> None:
    result = validate_sequence_input("ACDEFGHIKLMNPQRSTVWY")
    assert result == "ACDEFGHIKLMNPQRSTVWY"


def test_validate_sequence_input_rejects_invalid_sequence() -> None:
    with pytest.raises(ValueError, match="invalid amino acid"):
        validate_sequence_input("ACD123")


def test_validate_sequence_input_rejects_empty_sequence() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_sequence_input("   ")
