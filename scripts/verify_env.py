from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.utils.env_checks import run_preflight


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run local environment preflight checks")
    parser.add_argument("--min-free-gb", type=float, default=2.0, help="Minimum required free disk in GB")
    parser.add_argument("--cache-dir", type=Path, default=Path(".cache/huggingface"), help="Hugging Face cache directory")
    parser.add_argument("--work-path", type=Path, default=Path("."), help="Path for disk space checks")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    report = run_preflight(
        min_free_gb=args.min_free_gb,
        cache_dir=args.cache_dir,
        work_path=args.work_path,
    )

    for key in ("python", "disk", "cache", "cuda"):
        status = report[key]
        label = "PASS" if status["ok"] else "FAIL"
        print(f"[{label}] {key}: {status['message']}")

    overall = "PASS" if report["ok"] else "FAIL"
    print(f"Overall preflight: {overall}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
