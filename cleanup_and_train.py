#!/usr/bin/env python3
"""
Consolidated Model Pipeline: Cleanup + Training Automation

This script:
1. Removes all multi-model (v2a/v2b/v2c) artifacts
2. Prepares consolidated expanded dataset
3. Trains one consolidated model
4. Evaluates on held-out test split
"""

import os
import sys
from pathlib import Path
from datetime import datetime
import subprocess

ROOT = Path(__file__).parent

# Multi-model artifacts to remove
FILES_TO_REMOVE = [
    "config/sample_manifest_alt_err11275973.yaml",
    "config/sample_manifest_alt_err11275976.yaml",
    "config/sample_manifest_alt_err11275977.yaml",
    "compare_metrics.py",
    "data/processed/training_data_v2a.csv",
    "data/processed/training_data_v2b.csv",
    "data/processed/training_data_v2c.csv",
    "results/metrics_v2a.json",
]

def cleanup():
    """Remove all v2a/v2b/v2c multi-model artifacts."""
    print("=" * 80)
    print("CLEANUP: Removing multi-model (v2a/v2b/v2c) artifacts")
    print("=" * 80)
    
    removed = 0
    skipped = 0
    
    for file_path_str in FILES_TO_REMOVE:
        file_path = ROOT / file_path_str
        if file_path.exists():
            try:
                file_path.unlink()
                print(f"✓ Removed: {file_path_str}")
                removed += 1
            except Exception as e:
                print(f"✗ Failed to remove {file_path_str}: {e}")
        else:
            skipped += 1
    
    print("=" * 80)
    print(f"Summary: {removed} removed, {skipped} skipped (not found)")
    print("=" * 80)
    return True

def run_command(cmd: list, description: str) -> bool:
    """Execute a command and return success status."""
    print(f"\n{'='*80}")
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {description}")
    print(f"{'='*80}")
    print(f"Command: {' '.join(cmd)}\n")
    
    try:
        result = subprocess.run(cmd, check=True)
        print(f"\n✓ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n✗ {description} failed with exit code {e.returncode}")
        return False
    except Exception as e:
        print(f"\n✗ {description} failed: {e}")
        return False

def main():
    print("=" * 80)
    print("CONSOLIDATED MODEL PIPELINE")
    print("=" * 80)
    print("\nThis script will:")
    print("  1. Clean up multi-model artifacts (v2a/v2b/v2c)")
    print("  2. Prepare consolidated expanded dataset")
    print("  3. Train one consolidated model (45-90 min)")
    print("  4. Evaluate on held-out test split")
    print(f"\nEstimated time: 1.5-2.5 hours on standard laptop CPU\n")
    
    response = input("Press ENTER to start, or Ctrl+C to cancel...")
    
    # Step 1: Cleanup
    if not cleanup():
        return 1
    
    steps = [
        (
            ["python", "scripts/prepare_data.py",
             "--manifest", "config/sample_manifest_expanded.yaml",
             "--output-csv", "data/processed/training_data_expanded.csv",
             "--max-records", "5000"],
            "Preparing consolidated expanded dataset"
        ),
        (
            ["python", "scripts/train.py",
             "--profile", "8gb_laptop",
             "--input-csv", "data/processed/training_data_expanded.csv",
             "--output-dir", "results/model_expanded",
             "--test-csv-out", "data/processed/test_subset_expanded.csv"],
            "Training consolidated expanded model (45-90 min)"
        ),
        (
            ["python", "scripts/evaluate.py",
             "--model-path", "results/model_expanded",
             "--input-csv", "data/processed/test_subset_expanded.csv",
             "--metrics-out", "results/metrics_expanded.json"],
            "Evaluating consolidated expanded model"
        ),
    ]
    
    completed = 0
    failed = 0
    
    for cmd, description in steps:
        if run_command(cmd, description):
            completed += 1
        else:
            failed += 1
            response = input(f"\n⚠ Step failed. Continue? (y/n): ")
            if response.lower() != "y":
                break
    
    print(f"\n{'='*80}")
    print(f"PIPELINE COMPLETE")
    print(f"{'='*80}")
    print(f"Completed: {completed}/{len(steps)} steps")
    if failed > 0:
        print(f"Failed: {failed} steps")
        return 1
    else:
        print("✓ All steps completed successfully!")
        print(f"\nResults saved to:")
        print(f"  - Model: results/model_expanded/")
        print(f"  - Metrics: results/metrics_expanded.json")
        print(f"\nTo compare baseline vs expanded:")
        print(f"  - Baseline metrics: results/metrics/eval_metrics.json")
        print(f"  - Expanded metrics: results/metrics_expanded.json")
        return 0

if __name__ == "__main__":
    sys.exit(main())
