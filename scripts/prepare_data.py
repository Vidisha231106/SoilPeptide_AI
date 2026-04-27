from __future__ import annotations

import argparse
from pathlib import Path
import sys

from src.data.acquisition import resolve_sample_file
from src.data.fasta_loader import combine_and_shuffle, extract_safe_subset
from src.data.manifest import load_manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Prepare local training subset from manifest samples")
    parser.add_argument("--manifest", type=Path, required=True, help="Path to YAML sample manifest")
    parser.add_argument("--output-csv", type=Path, required=True, help="Output CSV path")
    parser.add_argument("--project-root", type=Path, default=Path("."), help="Project root for relative paths")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"), help="Download/cache directory")
    parser.add_argument("--max-records", type=int, default=10000, help="Max sequences per class")
    parser.add_argument("--seed", type=int, default=42, help="Shuffle seed")
    parser.add_argument("--allow-ambiguous", action="store_true", help="Allow ambiguous residues like X/B/Z")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    manifest = load_manifest(args.manifest)

    extracted = []
    for sample in manifest.samples:
        sample_path = resolve_sample_file(
            sample=sample,
            project_root=args.project_root,
            raw_dir=args.raw_dir,
        )
        subset, stats = extract_safe_subset(
            fasta_gz_path=sample_path,
            label=sample.label,
            max_records=args.max_records,
            allow_ambiguous=args.allow_ambiguous,
        )
        print(
            f"Sample {sample.sample_id} label={sample.label}: "
            f"seen={stats.total_seen} kept={stats.kept} invalid={stats.invalid} truncated={stats.truncated}"
        )
        extracted.append(subset)

    training_subset = combine_and_shuffle(extracted, seed=args.seed)
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    training_subset.to_csv(args.output_csv, index=False)
    print(f"Wrote {len(training_subset)} rows to {args.output_csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
