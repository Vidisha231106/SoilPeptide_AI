from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from src.inference.predictor import CarbonPredictor, prediction_to_dict


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run inference with trained SOC classifier")
    parser.add_argument("--model-path", required=True, help="Model directory or model id")
    parser.add_argument("--sequence", help="Single amino acid sequence to score")
    parser.add_argument(
        "--sequence-file",
        type=Path,
        help="Text file containing one sequence per line",
    )
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/huggingface"), help="HF cache dir")
    return parser


def _read_sequences(args: argparse.Namespace) -> list[str]:
    if args.sequence:
        return [args.sequence]
    if args.sequence_file:
        lines = args.sequence_file.read_text(encoding="utf-8").splitlines()
        return [line.strip() for line in lines if line.strip()]
    raise ValueError("Provide either --sequence or --sequence-file")


def main() -> int:
    args = build_parser().parse_args()
    sequences = _read_sequences(args)

    predictor = CarbonPredictor(
        model_name_or_path=args.model_path,
        cache_dir=args.cache_dir,
        local_files_only=Path(args.model_path).exists(),
    )
    predictions = predictor.predict_batch(sequences)
    payload = [prediction_to_dict(item) for item in predictions]
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
