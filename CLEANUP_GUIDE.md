# CLEANUP CHECKLIST — Multi-Model to Consolidated Model

Use this checklist to fully clean the repository of multi-model (v2a/v2b/v2c) artifacts.

## Files to Delete Manually

Since the environment doesn't support remote file deletion, delete these files:

### Config Manifests (3 files)
```
config/sample_manifest_alt_err11275973.yaml
config/sample_manifest_alt_err11275976.yaml
config/sample_manifest_alt_err11275977.yaml
```

### Data Artifacts (3 files)
```
data/processed/training_data_v2a.csv
data/processed/training_data_v2b.csv
data/processed/training_data_v2c.csv
```

### Results Artifacts (1 file)
```
results/metrics_v2a.json
```

### Scripts (1 file)
```
compare_metrics.py
```

**Total: 8 files to delete**

---

## Files Already Updated

✅ **Automated:** Run this to clean up:
```powershell
python cleanup_and_train.py
```

✅ **Updated:**
- `run_full_pipeline.py` → Now has cleanup + training
- `cleanup_and_train.py` → New: standalone cleanup + consolidated training
- `README.md` → Removed multi-model references
- `PROJECT_DEVELOPMENT_CLEAN.md` → Created: fully cleaned version

---

## What Remains (Consolidated Model Only)

After cleanup, the repo will have:

### Config
```
config/sample_manifest.yaml              (baseline: 2 samples)
config/sample_manifest_expanded.yaml     (expanded: 1 low + 3 high, consolidated)
```

### Training Data Outputs
```
data/processed/training_subset.csv           (baseline v1)
data/processed/training_data_expanded.csv    (expanded v2 consolidated)
data/processed/test_subset.csv               (baseline test)
data/processed/test_subset_expanded.csv      (expanded test)
```

### Models
```
results/models/soil_poc_model/           (baseline v1)
results/model_expanded/                  (consolidated expanded v2)
```

### Metrics
```
results/metrics/eval_metrics.json        (baseline v1)
results/metrics_expanded.json            (consolidated expanded v2)
```

---

## Next Steps

1. **Delete the 8 files listed above** (or run `python cleanup_and_train.py`)
2. **Rename `PROJECT_DEVELOPMENT_CLEAN.md` → `PROJECT_DEVELOPMENT.md`** if desired
3. **Follow the consolidated workflow** in PROJECT_DEVELOPMENT.md:
   - Phase A: Baseline (v1)
   - Phase B: Expanded (v2 — one consolidated model)
   - Phase C: Compare

---

## Command Summary

```powershell
# Automatic cleanup + consolidated training
python cleanup_and_train.py

# Or manual steps:
python scripts/prepare_data.py --manifest config/sample_manifest_expanded.yaml --output-csv data/processed/training_data_expanded.csv --max-records 5000
python scripts/train.py --profile 8gb_laptop --input-csv data/processed/training_data_expanded.csv --output-dir results/model_expanded --test-csv-out data/processed/test_subset_expanded.csv
python scripts/evaluate.py --model-path results/model_expanded --input-csv data/processed/test_subset_expanded.csv --metrics-out results/metrics_expanded.json
```
