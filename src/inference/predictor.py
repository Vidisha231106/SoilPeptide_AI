from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.data.fasta_loader import is_valid_sequence, normalize_sequence


def validate_sequence_input(sequence: str, allow_ambiguous: bool = True) -> str:
    normalized = normalize_sequence(sequence)
    if not normalized:
        raise ValueError("Sequence cannot be empty")
    if not is_valid_sequence(normalized, allow_ambiguous=allow_ambiguous):
        raise ValueError("Sequence contains invalid amino acid characters")
    return normalized


@dataclass(frozen=True)
class Prediction:
    label: int
    probability_low_soc: float
    probability_high_soc: float


class CarbonPredictor:
    def __init__(
        self,
        model_name_or_path: str,
        max_length: int = 128,
        cache_dir: str | Path | None = None,
        local_files_only: bool = False,
    ) -> None:
        if max_length != 128:
            raise ValueError("max_length is fixed to 128 for this project")

        from src.models.esm_wrapper import load_classification_model, load_tokenizer

        self.max_length = max_length
        self.tokenizer = load_tokenizer(
            model_name_or_path=model_name_or_path,
            cache_dir=cache_dir,
            local_files_only=local_files_only,
        )
        self.model = load_classification_model(
            model_name_or_path=model_name_or_path,
            cache_dir=cache_dir,
            local_files_only=local_files_only,
            num_labels=2,
            device="cpu",
        )
        self.model.eval()

    def predict_one(self, sequence: str) -> Prediction:
        output = self.predict_batch([sequence])[0]
        return output

    def predict_batch(self, sequences: list[str]) -> list[Prediction]:
        if not sequences:
            return []

        clean = [validate_sequence_input(seq) for seq in sequences]

        try:
            import torch
        except ImportError as exc:  # pragma: no cover
            raise ImportError("torch is required for inference") from exc

        encoded = self.tokenizer(
            clean,
            return_tensors="pt",
            truncation=True,
            max_length=self.max_length,
            padding=True,
        )

        with torch.no_grad():
            outputs = self.model(**encoded)
            probs = torch.nn.functional.softmax(outputs.logits, dim=-1)

        predictions: list[Prediction] = []
        for row in probs:
            low = float(row[0].item())
            high = float(row[1].item())
            label = int(high >= low)
            predictions.append(
                Prediction(
                    label=label,
                    probability_low_soc=low,
                    probability_high_soc=high,
                )
            )
        return predictions


def prediction_to_dict(prediction: Prediction) -> dict[str, Any]:
    return {
        "label": prediction.label,
        "probability_low_soc": prediction.probability_low_soc,
        "probability_high_soc": prediction.probability_high_soc,
    }
