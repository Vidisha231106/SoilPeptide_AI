# Project Development Guide

This guide is the single, practical workflow to develop, run, and expand this SOC classifier project end-to-end.

---

## 0. Current Status (Implemented vs Pending)

### Already implemented in this repo

- [x] Baseline pipeline scripts exist (`prepare_data.py`, `train.py`, `evaluate.py`, `infer.py`)
- [x] Baseline manifest exists (`config/sample_manifest.yaml`)
- [x] Expanded manifest created:
   - `config/sample_manifest_expanded.yaml` (consolidated expanded training set)
- [x] Helper scripts created:
   - `compress_datasets.py`
   - `run_full_pipeline.py`
- [x] Project documentation consolidated in this file

### Pending (you need to run)

- [ ] Download the 4 alternate `.faa` files
- [ ] Compress them to `.faa.gz`
- [ ] Prepare one consolidated expanded training CSV
- [ ] Train one consolidated expanded model
- [ ] Evaluate expanded model on held-out test split
- [ ] Decide whether to move to v3 (more samples per class)

---

## 1. Goal

Build and evaluate a binary protein-sequence classifier for:

- **Class 0 (low SOC)**
- **Class 1 (high SOC)**

Then expand from the baseline 2-sample setup to alternate biological samples and compare performance robustness.

---

## 2. Prerequisites

1. Python 3.10+
2. (Optional UI) Node.js 18+
3. Stable internet connection for MGnify downloads
4. Recommended machine: 8 GB RAM (16 GB if scaling sample counts)

Install dependencies:

```powershell
pip install -r requirements-dev.txt
pip install -r requirements-api.txt
```

Run environment check:

```powershell
python scripts/verify_env.py --min-free-gb 2
```

---

## 3. Core Files You Will Use

- Baseline manifest: `config/sample_manifest.yaml`
- Expanded manifest:
   - `config/sample_manifest_expanded.yaml` (consolidated expanded training set)
- Data prep: `scripts/prepare_data.py`
- Train: `scripts/train.py`
- Evaluate: `scripts/evaluate.py`
- Inference: `scripts/infer.py`
- Helpers:
   - `compress_datasets.py`
   - `run_full_pipeline.py`

---

## 4. Datasets to Download (Expansion Set)

Download these 4 files into `data/raw/`:

| Class | Sample | Run | Analysis | File name | Source page |
|---|---|---|---|---|
| Low SOC | ERS14960646 | ERR11275970 | MGYA00643875 | `ERR11275970_MERGED_FASTQ_CDS.faa` | `https://www.ebi.ac.uk/metagenomics/analyses/MGYA00643875#download` |
| High SOC | ERS14960649 | ERR11275973 | MGYA00643876 | `ERR11275973_MERGED_FASTQ_CDS.faa` | `https://www.ebi.ac.uk/metagenomics/analyses/MGYA00643876#download` |
| High SOC | ERS14960652 | ERR11275976 | MGYA00643877 | `ERR11275976_MERGED_FASTQ_CDS.faa` | `https://www.ebi.ac.uk/metagenomics/analyses/MGYA00643877#download` |
| High SOC | ERS14960653 | ERR11275977 | MGYA00643878 | `ERR11275977_MERGED_FASTQ_CDS.faa` | `https://www.ebi.ac.uk/metagenomics/analyses/MGYA00643878#download` |

FTP URL pattern:

```text
https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/{MGYA}/functional-annotation/stats/{RUN}_MERGED_FASTQ_CDS.faa
```

Direct download commands (exactly what to download):

```powershell
mkdir -Force data\raw

curl.exe -L -o "data\raw\ERR11275970_MERGED_FASTQ_CDS.faa" "https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/MGYA00643875/functional-annotation/stats/ERR11275970_MERGED_FASTQ_CDS.faa"
curl.exe -L -o "data\raw\ERR11275973_MERGED_FASTQ_CDS.faa" "https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/MGYA00643876/functional-annotation/stats/ERR11275973_MERGED_FASTQ_CDS.faa"
curl.exe -L -o "data\raw\ERR11275976_MERGED_FASTQ_CDS.faa" "https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/MGYA00643877/functional-annotation/stats/ERR11275976_MERGED_FASTQ_CDS.faa"
curl.exe -L -o "data\raw\ERR11275977_MERGED_FASTQ_CDS.faa" "https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/MGYA00643878/functional-annotation/stats/ERR11275977_MERGED_FASTQ_CDS.faa"
```

---

## 5. Phase A — Baseline Run (v1)

Use the default manifest (`config/sample_manifest.yaml`) to reproduce the baseline.

```powershell
python scripts/prepare_data.py --manifest config/sample_manifest.yaml --output-csv data/processed/training_subset.csv --max-records 10000
python scripts/train.py --profile 8gb_laptop --input-csv data/processed/training_subset.csv --output-dir results/models/soil_poc_model
python scripts/evaluate.py --model-path results/models/soil_poc_model --input-csv data/processed/test_subset.csv --metrics-out results/metrics/eval_metrics.json
```

Optional inference:

```powershell
python scripts/infer.py --model-path results/models/soil_poc_model --sequence MKALTARQQEVFDLIRDHISQTGMPPTRAEIAQRLGFR
```

---

## 6. Phase B — Expand With Consolidated Dataset (v2)

### Step 1: Compress downloaded `.faa` files

```powershell
python compress_datasets.py
```

### Step 2: Prepare one consolidated expanded dataset

```powershell
python scripts/prepare_data.py --manifest config/sample_manifest_expanded.yaml --output-csv data/processed/training_data_expanded.csv --max-records 5000
```

### Step 3: Train one consolidated model

```powershell
python scripts/train.py --profile 8gb_laptop --input-csv data/processed/training_data_expanded.csv --output-dir results/model_expanded --test-csv-out data/processed/test_subset_expanded.csv
```

### Step 4: Evaluate on held-out test split

```powershell
python scripts/evaluate.py --model-path results/model_expanded --input-csv data/processed/test_subset_expanded.csv --metrics-out results/metrics_expanded.json
```

### Optional: run all steps in sequence

```powershell
python run_full_pipeline.py
```

---

## 7. Phase C — Compare v1 vs Expanded

Compare baseline and expanded runs by reading:

- `results/metrics/eval_metrics.json` (v1 baseline)
- `results/metrics_expanded.json` (consolidated expanded)

Interpretation rule of thumb:

- If expanded run is near or above baseline and **ROC-AUC ~0.70+**, signal likely improves with broader training data.
- If expanded run drops heavily, class/sample imbalance or distribution shift likely needs correction.

---

## 8. Target Milestones

| Stage | Samples per class | Total sequences | Typical goal |
|---|---:|---:|---|
| v1 baseline | 1 | 10,000 | Reproduce baseline behavior |
| v2 good PoC | 4 total (1 low + 3 high) | 20,000 (at 5k/sample) | Expand training coverage with one consolidated model |
| v3 strong PoC | 5 | 50,000 | Improve generalization |
| publication-grade | 10+ | 100,000+ | Strong external validity |

---

## 9. What to Keep in Git vs Not

Commit:

- Code, configs, manifests, scripts, docs, metrics JSON

Do **not** commit:

- Large raw data files (`.faa`, `.faa.gz`)

---

## 10. Troubleshooting

- **Manifest validation error about labels**: manifest must include at least one low (`label=0`) and at least one high (`label=1`) sample.
- **OOM / slow training**: keep `8gb_laptop`, reduce `--max-records`, or use `16gb_laptop` profile on stronger hardware.
- **Bad metrics**: ensure evaluation uses held-out test split or consistent protocol across models.
- **Download failures**: retry with browser/manual download, then place files in `data/raw/`.

---

## 11. Recommended Execution Order (One-Line Checklist)

1. Install dependencies  
2. Verify environment  
3. Run baseline v1  
4. Download 4 alternate datasets  
5. Compress files  
6. Prepare consolidated expanded CSV  
7. Train consolidated expanded model  
8. Evaluate on held-out test split  
9. Compare v1 vs expanded metrics  
10. Decide next expansion stage  

---

## 12. Actionable To-Do List

Use this as your working checklist:

- [ ] Download all 4 alternate `.faa` files to `data/raw/` (see Section 4 commands)
- [ ] Verify files exist in `data/raw/`
- [ ] Run `python compress_datasets.py`
- [ ] Verify `.faa.gz` files were created
- [ ] Run expanded prep command
- [ ] Train expanded model
- [ ] Evaluate expanded model to `results/metrics_expanded.json`
- [ ] Compare `results/metrics/eval_metrics.json` vs `results/metrics_expanded.json`
- [ ] Record conclusion: better generalization vs distribution-shift risk
