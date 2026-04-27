from __future__ import annotations

import argparse
import logging
from pathlib import Path
import sys

import pandas as pd

from src.config import load_profile, set_global_seed
from src.data.dataset import SoilMetagenomicDataset
from src.data.splits import assert_no_overlap, split_dataset
from src.models.esm_wrapper import load_classification_model, load_tokenizer
from src.training.trainer import build_training_arguments, create_trainer, train_and_save

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("train")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Train binary SOC classifier locally on CPU")
    parser.add_argument("--profile", default="8gb_laptop", help="Profile name in config/ directory")
    parser.add_argument("--config-dir", type=Path, default=Path("config"), help="Configuration directory")
    parser.add_argument("--input-csv", type=Path, required=True, help="Prepared CSV with sequence/label")
    parser.add_argument("--output-dir", type=Path, required=True, help="Directory to save trained model")
    parser.add_argument("--logging-dir", type=Path, default=Path("results/logs"), help="Trainer logging directory")
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/huggingface"), help="HF cache path")
    parser.add_argument(
        "--test-csv-out",
        type=Path,
        default=Path("data/processed/test_subset.csv"),
        help="Where to save the held-out test split for later evaluation",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    config = load_profile(args.profile, args.config_dir)
    set_global_seed(config.seed)

    logger.info("Loading input CSV: %s", args.input_csv)
    frame = pd.read_csv(args.input_csv)
    required_columns = {"sequence", "label"}
    if not required_columns.issubset(frame.columns):
        missing = ", ".join(sorted(required_columns.difference(frame.columns)))
        raise ValueError(f"Input CSV missing required columns: {missing}")

    logger.info("Total rows loaded: %d — splitting 70/15/15", len(frame))
    splits = split_dataset(frame, seed=config.seed)
    assert_no_overlap(splits)

    train_size = len(splits["train"])
    val_size = len(splits["val"])
    test_size = len(splits["test"])
    logger.info("Split sizes — train: %d | val: %d | test: %d", train_size, val_size, test_size)

    # Save the test split for use by evaluate.py (avoids evaluating on training data)
    args.test_csv_out.parent.mkdir(parents=True, exist_ok=True)
    splits["test"].to_csv(args.test_csv_out, index=False)
    logger.info("Test split saved to: %s", args.test_csv_out)

    logger.info("Loading tokenizer: %s", config.model_name)
    tokenizer = load_tokenizer(config.model_name, cache_dir=args.cache_dir)

    logger.info("Loading model: %s (num_labels=%d, device=cpu)", config.model_name, config.num_labels)
    model = load_classification_model(
        model_name_or_path=config.model_name,
        num_labels=config.num_labels,
        cache_dir=args.cache_dir,
        device="cpu",
    )

    if config.gradient_checkpointing and hasattr(model, "gradient_checkpointing_enable"):
        logger.info("Enabling gradient checkpointing")
        model.gradient_checkpointing_enable()

    train_dataset = SoilMetagenomicDataset(
        sequences=splits["train"]["sequence"].tolist(),
        labels=splits["train"]["label"].tolist(),
        tokenizer=tokenizer,
        max_length=config.max_length,
    )
    eval_dataset = SoilMetagenomicDataset(
        sequences=splits["val"]["sequence"].tolist(),
        labels=splits["val"]["label"].tolist(),
        tokenizer=tokenizer,
        max_length=config.max_length,
    )

    # Ensure the HF Trainer logging directory exists before Trainer is initialized
    args.logging_dir.mkdir(parents=True, exist_ok=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    training_args = build_training_arguments(
        config=config,
        output_dir=args.output_dir,
        logging_dir=args.logging_dir,
    )
    trainer = create_trainer(
        model=model,
        training_args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset if config.eval_strategy != "no" else None,
    )

    logger.info("Starting training — epochs: %d | batch: %d", config.num_epochs, config.batch_size)
    metrics = train_and_save(trainer=trainer, output_dir=args.output_dir, tokenizer=tokenizer)
    logger.info("Training completed. Model saved to: %s", args.output_dir)
    logger.info("Training metrics: %s", metrics)
    return 0


if __name__ == "__main__":
    sys.exit(main())
