# Soil Metagenomics Binary Classifier (Laptop-Safe)

This repository implements a CPU-only proof of concept for binary classification of protein
sequences from two MGnify soil samples:

- Class `0`: low soil organic carbon (SOC) — sample SRS591973 (SOC = 11.95)
- Class `1`: high soil organic carbon (SOC) — sample SRS591969 (SOC = 22.5)

Both samples come from the same study (MGYS00000980) for comparability.

The workflow is storage-safe and does not require full MGnify archive downloads.

## Core Constraints

- Model: `facebook/esm2_t6_8M_UR50D`
- Task: `num_labels=2`
- Max sequence length: `128`
- Max records: `10,000` per class (20,000 total)
- CPU-only execution: enabled in training config
- Data split: 70 % train / 15 % val / 15 % test (stratified, deduplicated, leak-free)

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements-dev.txt
```

### 2. Verify environment

```bash
python scripts/verify_env.py --min-free-gb 2
```

### 3. Prepare data (auto-downloads from MGnify, subsets to CSV)

```bash
python scripts/prepare_data.py \
  --manifest config/sample_manifest.yaml \
  --output-csv data/processed/training_subset.csv \
  --max-records 10000
```

### 4. Train (8 GB laptop profile)

The train script automatically saves the held-out **test split** to
`data/processed/test_subset.csv` for use by the evaluation step.

```bash
python scripts/train.py \
  --profile 8gb_laptop \
  --input-csv data/processed/training_subset.csv \
  --output-dir results/models/soil_poc_model
```

### 5. Evaluate on the held-out test split

> ⚠️ Always evaluate on `test_subset.csv` (saved by the train script), **not** the full
> `training_subset.csv`, to avoid inflated metrics from training-data leakage.

```bash
python scripts/evaluate.py \
  --model-path results/models/soil_poc_model \
  --input-csv data/processed/test_subset.csv \
  --metrics-out results/metrics/eval_metrics.json
```

### 6. Inference

```bash
python scripts/infer.py \
  --model-path results/models/soil_poc_model \
  --sequence MKALTARQQEVFDLIRDHISQTGMPPTRAEIAQRLGFR
```

## Compute Requirements

| Resource | Requirement |
|----------|-------------|
| RAM | ~3–4 GB peak (batch=4, 8gb_laptop profile) |
| Disk | ~500 MB (.faa.gz cache + model checkpoint) |
| GPU | Not required — trained on CPU |
| Time (1 epoch, 14k steps) | ~45–90 min on a modern laptop CPU |

## Tests

```bash
pytest
```

## Project Structure

```
scripts/          # Entry-point CLIs: verify_env, prepare_data, train, evaluate, infer
src/
  config.py       # RunConfig dataclass and YAML profile loader
  data/           # FASTA streaming, manifest, dataset, splits
  models/         # ESM-2 tokenizer and classifier wrapper
  training/       # HF Trainer builder, metrics (Accuracy/F1/ROC-AUC/CM), callbacks
  inference/      # CarbonPredictor batch inference
  utils/          # Environment preflight checks
config/           # YAML profiles: defaults, 8gb_laptop, 16gb_laptop, test
data/             # raw/ (downloaded .faa.gz), processed/ (CSV subsets)
results/          # models/ (checkpoints), logs/ (HF training logs), metrics/ (JSON)
tests/            # unit/, smoke/, integration/
```
