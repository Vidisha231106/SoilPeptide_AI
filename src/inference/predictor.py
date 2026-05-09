from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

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

    def predict_with_attention(self, sequence: str) -> tuple[Prediction, dict[str, Any]]:
        clean = validate_sequence_input(sequence)
        clean = clean[: self.max_length]

        try:
            import torch
        except ImportError as exc:  # pragma: no cover
            raise ImportError("torch is required for inference") from exc

        encoded = self.tokenizer(
            clean,
            return_tensors="pt",
            truncation=True,
            max_length=self.max_length,
            padding=False,
        )

        with torch.no_grad():
            outputs = self.model(**encoded, output_attentions=True)
            probs = torch.nn.functional.softmax(outputs.logits, dim=-1)[0]

        low = float(probs[0].item())
        high = float(probs[1].item())
        label = int(high >= low)
        prediction = Prediction(
            label=label,
            probability_low_soc=low,
            probability_high_soc=high,
        )

        last_layer = outputs.attentions[-1]
        attn_avg = last_layer[0].mean(dim=0)
        token_importance = attn_avg.sum(dim=0).cpu().numpy()

        input_ids = encoded["input_ids"][0].tolist()
        special_ids = {
            self.tokenizer.cls_token_id,
            self.tokenizer.eos_token_id,
            self.tokenizer.pad_token_id,
        }
        special_ids.discard(None)
        tokens = self.tokenizer.convert_ids_to_tokens(input_ids)

        aa_scores: list[float] = []
        seq_idx = 0
        for tok_idx, tok_id in enumerate(input_ids):
            if tok_id in special_ids:
                continue
            if seq_idx < len(clean):
                aa_scores.append(float(token_importance[tok_idx]))
                seq_idx += 1

        orig_len = len(clean)
        if len(aa_scores) < orig_len:
            aa_scores.extend([0.0] * (orig_len - len(aa_scores)))
        else:
            aa_scores = aa_scores[:orig_len]

        arr = np.array(aa_scores, dtype=np.float32)
        mn, mx = float(arr.min()), float(arr.max())
        if mx > mn:
            arr = (arr - mn) / (mx - mn)

        best_score = -1.0
        best_start = 0
        best_length = 5
        for win in range(5, 9):
            for start in range(len(arr) - win + 1):
                score = float(arr[start:start + win].mean())
                if score > best_score:
                    best_score = score
                    best_start = start
                    best_length = win

        peak_motif = clean[best_start: best_start + best_length]

        attention = {
            "attention_scores": arr.tolist(),
            "peak_motif": peak_motif,
            "peak_start": best_start,
        }
        return prediction, attention


def prediction_to_dict(prediction: Prediction) -> dict[str, Any]:
    return {
        "label": prediction.label,
        "probability_low_soc": prediction.probability_low_soc,
        "probability_high_soc": prediction.probability_high_soc,
    }
