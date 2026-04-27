from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from src.config import load_profile
from src.models.esm_wrapper import load_classification_model, load_tokenizer, predict_probabilities
from src.training.metrics import evaluate_logits

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("evaluate")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Evaluate trained SOC model on a labeled CSV")
    parser.add_argument("--model-path", type=Path, required=True, help="Path to saved model directory")
    parser.add_argument(
        "--input-csv",
        type=Path,
        required=True,
        help="CSV with sequence and label columns. Use the held-out test split "
             "(data/processed/test_subset.csv), NOT the full training CSV.",
    )
    parser.add_argument("--metrics-out", type=Path, required=True, help="Where to write metrics JSON")
    parser.add_argument("--config-dir", type=Path, default=Path("config"), help="Config directory")
    parser.add_argument("--profile", default="defaults", help="Profile for max length and cache defaults")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = load_profile(args.profile, args.config_dir)

    logger.info("Loading evaluation CSV: %s", args.input_csv)
    frame = pd.read_csv(args.input_csv)

    if "sequence" not in frame.columns or "label" not in frame.columns:
        raise ValueError("Input CSV must include sequence and label columns")

    logger.info("Evaluation rows: %d | class distribution: %s", len(frame), frame["label"].value_counts().to_dict())

    logger.info("Loading tokenizer from: %s", args.model_path)
    tokenizer = load_tokenizer(str(args.model_path), cache_dir=config.hf_cache_dir, local_files_only=True)

    logger.info("Loading model from: %s", args.model_path)
    model = load_classification_model(
        model_name_or_path=str(args.model_path),
        num_labels=config.num_labels,
        cache_dir=config.hf_cache_dir,
        local_files_only=True,
        device="cpu",
    )

    logger.info("Running inference on %d sequences …", len(frame))
    # predict_probabilities returns softmax probabilities, shape (N, 2)
    probs = predict_probabilities(
        model=model,
        tokenizer=tokenizer,
        sequences=frame["sequence"].astype(str).tolist(),
        max_length=config.max_length,
    )
    probs_np = probs.detach().cpu().numpy()   # shape (N, 2): [p_low_soc, p_high_soc]
    labels = frame["label"].to_numpy(dtype=np.int64)

    # evaluate_logits works correctly with softmax probabilities:
    # argmax(softmax) == argmax(logits), and ROC-AUC uses probs[:, 1] which is correct.
    metrics = evaluate_logits(logits=probs_np, labels=labels)

    args.metrics_out.parent.mkdir(parents=True, exist_ok=True)
    args.metrics_out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    logger.info("Evaluation complete. Metrics saved to: %s", args.metrics_out)
    print(json.dumps(metrics, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
