from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import random
from typing import Any

import yaml


@dataclass(frozen=True)
class RunConfig:
    model_name: str = "facebook/esm2_t6_8M_UR50D"
    num_labels: int = 2
    max_length: int = 128
    batch_size: int = 8
    eval_batch_size: int = 8
    num_epochs: int = 1
    learning_rate: float = 2e-5
    weight_decay: float = 0.01
    warmup_steps: int = 100
    logging_steps: int = 50
    seed: int = 42
    gradient_checkpointing: bool = False
    disable_tqdm: bool = True
    eval_strategy: str = "no"
    eval_steps: int | None = None
    max_records_per_class: int = 10000
    min_free_disk_gb: float = 2.0
    hf_cache_dir: str = ".cache/huggingface"


def _read_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config file must contain a mapping: {path}")
    return data


def _merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    merged.update(override)
    return merged


def load_profile(profile: str, config_dir: str | Path = "config") -> RunConfig:
    config_root = Path(config_dir)
    defaults_path = config_root / "defaults.yaml"
    if not defaults_path.exists():
        raise FileNotFoundError(f"Missing defaults config: {defaults_path}")

    defaults = _read_yaml(defaults_path)
    profile_path = config_root / f"{profile}.yaml"
    if profile and profile != "defaults":
        if not profile_path.exists():
            raise FileNotFoundError(f"Missing profile config: {profile_path}")
        profile_data = _read_yaml(profile_path)
        merged = _merge_dicts(defaults, profile_data)
    else:
        merged = defaults

    # YAML safe_load treats bare `no` as boolean False.
    # Normalise eval_strategy back to the string "no" if that happened.
    if "eval_strategy" in merged and merged["eval_strategy"] is False:
        merged["eval_strategy"] = "no"

    cfg = RunConfig(**merged)
    if cfg.max_length != 128:
        raise ValueError("max_length is fixed to 128 for local CPU constraints")
    return cfg


def set_global_seed(seed: int) -> None:
    random.seed(seed)

    try:
        import numpy as np

        np.random.seed(seed)
    except Exception:
        pass

    try:
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except Exception:
        pass


def config_as_dict(config: RunConfig) -> dict[str, Any]:
    return asdict(config)
