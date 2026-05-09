from __future__ import annotations

from pathlib import Path
import time
from typing import Any


def _require_dependencies() -> tuple[Any, Any]:
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError as exc:  # pragma: no cover
        raise ImportError("torch and transformers are required for model operations") from exc
    return torch, (AutoModelForSequenceClassification, AutoTokenizer)


def load_tokenizer(
    model_name_or_path: str,
    cache_dir: str | Path | None = None,
    local_files_only: bool = False,
) -> Any:
    _, (_, auto_tokenizer) = _require_dependencies()
    return auto_tokenizer.from_pretrained(
        model_name_or_path,
        cache_dir=str(cache_dir) if cache_dir else None,
        local_files_only=local_files_only,
    )


def load_classification_model(
    model_name_or_path: str,
    num_labels: int = 2,
    cache_dir: str | Path | None = None,
    local_files_only: bool = False,
    device: str = "cpu",
    attn_implementation: str | None = None,
    retry_attempts: int = 3,
    retry_delay_seconds: float = 2.0,
) -> Any:
    torch, (auto_model, _) = _require_dependencies()
    last_error: Exception | None = None

    for _ in range(retry_attempts):
        try:
            model_kwargs: dict[str, Any] = {}
            if attn_implementation:
                model_kwargs["attn_implementation"] = attn_implementation
            model = auto_model.from_pretrained(
                model_name_or_path,
                num_labels=num_labels,
                cache_dir=str(cache_dir) if cache_dir else None,
                local_files_only=local_files_only,
                **model_kwargs,
            )
            if attn_implementation and hasattr(model, "config"):
                model.config.attn_implementation = attn_implementation
            model.to(torch.device(device))
            return model
        except Exception as exc:  # pragma: no cover
            last_error = exc
            time.sleep(retry_delay_seconds)

    assert last_error is not None
    raise RuntimeError(f"Unable to load model after {retry_attempts} attempts") from last_error


def predict_probabilities(
    model: Any,
    tokenizer: Any,
    sequences: list[str],
    max_length: int = 128,
) -> Any:
    torch, _ = _require_dependencies()
    encoded = tokenizer(
        sequences,
        return_tensors="pt",
        truncation=True,
        max_length=max_length,
        padding=True,
    )
    model.eval()
    with torch.no_grad():
        outputs = model(**encoded)
        probabilities = torch.nn.functional.softmax(outputs.logits, dim=-1)
    return probabilities
