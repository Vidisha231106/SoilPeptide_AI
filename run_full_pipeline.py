import os
import sys
from pathlib import Path

# Cleanup script: remove all v2a/v2b/v2c multi-model artifacts
ROOT = Path(__file__).parent

files_to_remove = [
    # Config manifests
    "config/sample_manifest_alt_err11275973.yaml",
    "config/sample_manifest_alt_err11275976.yaml",
    "config/sample_manifest_alt_err11275977.yaml",
    # Scripts
    "compare_metrics.py",
    # Data artifacts
    "data/processed/training_data_v2a.csv",
    "data/processed/training_data_v2b.csv",
    "data/processed/training_data_v2c.csv",
    # Results
    "results/metrics_v2a.json",
]

print("=" * 80)
print("MULTI-MODEL CLEANUP: Removing v2a/v2b/v2c artifacts")
print("=" * 80)

removed_count = 0
skipped_count = 0

for file_path_str in files_to_remove:
    file_path = ROOT / file_path_str
    if file_path.exists():
        try:
            file_path.unlink()
            print(f"✓ Removed: {file_path_str}")
            removed_count += 1
        except Exception as e:
            print(f"✗ Failed to remove {file_path_str}: {e}")
    else:
        print(f"- Skipped (not found): {file_path_str}")
        skipped_count += 1

print("=" * 80)
print(f"Summary: {removed_count} removed, {skipped_count} skipped")
print("=" * 80)
print("\nRemaining artifacts use only:")
print("  - config/sample_manifest.yaml (baseline)")
print("  - config/sample_manifest_expanded.yaml (consolidated expanded)")
print("  - results/model_expanded (consolidated expanded model)")
print("  - results/metrics_expanded.json (consolidated expanded metrics)")

