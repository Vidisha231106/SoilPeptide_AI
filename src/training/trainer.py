from __future__ import annotations

from pathlib import Path
from typing import Any

from src.config import RunConfig
from src.training.callbacks import MemoryUsageCallback
from src.training.metrics import compute_metrics


def _require_transformers() -> tuple[Any, Any]:
    try:
        from transformers import Trainer, TrainingArguments
    except ImportError as exc:  # pragma: no cover
        raise ImportError("transformers is required for training") from exc
    return Trainer, TrainingArguments


def build_training_arguments(config: RunConfig, output_dir: str | Path, logging_dir: str | Path) -> Any:
    _, training_arguments_class = _require_transformers()

    kwargs: dict[str, Any] = {
        "output_dir": str(output_dir),
        "num_train_epochs": config.num_epochs,
        "per_device_train_batch_size": config.batch_size,
        "per_device_eval_batch_size": config.eval_batch_size,
        "learning_rate": config.learning_rate,
        "weight_decay": config.weight_decay,
        "warmup_steps": config.warmup_steps,
        "logging_dir": str(logging_dir),
        "logging_steps": config.logging_steps,
        "disable_tqdm": config.disable_tqdm,
        "save_strategy": "epoch",
        "seed": config.seed,
        "report_to": [],
    }

    fields = getattr(training_arguments_class, "__dataclass_fields__", {})
    if "use_cpu" in fields:
        kwargs["use_cpu"] = True
    else:
        kwargs["no_cuda"] = True

    # Always set eval_strategy explicitly — newer transformers versions fail enum
    # validation if it's absent or a boolean. YAML safe_load converts bare `no`
    # to Python False, so we normalise here as a belt-and-suspenders guard.
    _eval_strategy = config.eval_strategy
    if _eval_strategy is False or _eval_strategy == "false":
        _eval_strategy = "no"
    kwargs["eval_strategy"] = _eval_strategy
    if _eval_strategy != "no" and config.eval_steps is not None:
        kwargs["eval_steps"] = config.eval_steps

    return training_arguments_class(**kwargs)


def create_trainer(
    model: Any,
    training_args: Any,
    train_dataset: Any,
    eval_dataset: Any | None = None,
) -> Any:
    trainer_class, _ = _require_transformers()
    callbacks = [MemoryUsageCallback()]
    return trainer_class(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        compute_metrics=compute_metrics if eval_dataset is not None else None,
        callbacks=callbacks,
    )


def train_and_save(trainer: Any, output_dir: str | Path, tokenizer: Any | None = None) -> dict[str, Any]:
    train_result = trainer.train()
    trainer.save_model(str(output_dir))
    if tokenizer is not None:
        tokenizer.save_pretrained(str(output_dir))
    return dict(train_result.metrics)
