## Soil Carbon Classifier: Simple Plan

### 1) What You Need To Know First
- You do not need an API key for MGnify in this workflow.
- I already used public MGnify API endpoints to identify candidate low/high carbon samples.
- I have not downloaded the full MGnify archive.
- You do not need to manually browse MGnify if you use the manifest in this repo, because it already has direct file URLs.

### 2) Exact Datasets Selected (Recommended Pair)
- Low carbon sample: SRS591973 (total organic carbon: 11.95)
- High carbon sample: SRS591969 (total organic carbon: 22.5)
- Same study: MGYS00000980 (good for comparability)

Files configured in manifest:
- Low (.faa.gz): https://www.ebi.ac.uk/metagenomics/api/v1/analyses/MGYA00047118/file/SRR1238324_MERGED_FASTQ_CDS.faa.gz
- High (.faa.gz): https://www.ebi.ac.uk/metagenomics/api/v1/analyses/MGYA00047034/file/SRR1238275_MERGED_FASTQ_CDS.faa.gz

### 3) Ordered To-Do List
1. Activate your virtual environment.
2. Install all dependencies (includes `accelerate` and `biopython` now required):
   - pip install -r requirements-dev.txt
3. Run environment check:
   - python scripts/verify_env.py --min-free-gb 2
4. Prepare data from MGnify URLs (auto-download + subset + CSV build):
   - python scripts/prepare_data.py --manifest config/sample_manifest.yaml --output-csv data/processed/training_subset.csv --max-records 10000
5. Train model (8GB profile). This also saves data/processed/test_subset.csv automatically:
   - python scripts/train.py --profile 8gb_laptop --input-csv data/processed/training_subset.csv --output-dir results/models/soil_poc_model
6. Evaluate on the held-out TEST SPLIT (not the full training CSV — that would inflate metrics):
   - python scripts/evaluate.py --model-path results/models/soil_poc_model --input-csv data/processed/test_subset.csv --metrics-out results/metrics/eval_metrics.json
7. Run inference:
   - python scripts/infer.py --model-path results/models/soil_poc_model --sequence MKALTARQQEVFDLIRDHISQTGMPPTRAEIAQRLGFR

### 4) What Is Already Tested
- Automated tests: 17 passed (pytest).
- Lint checks: passed (ruff).
- Environment preflight script: passed.
- CLI wiring: all core scripts run with --help successfully.
- MGnify metadata scan: completed on 1000 soil samples; carbon-tagged samples found and ranked.

### 5) Bugs Fixed (April 2026)
- **evaluate.py**: Evaluation now correctly uses the held-out test split, not training data. Variable naming clarified (probs_np instead of logits).
- **src/data/acquisition.py**: Removed unreachable `return target_path` after `raise RuntimeError`.
- **requirements.txt + pyproject.toml**: Added `accelerate>=0.26` (required by HF Trainer for gradient checkpointing) and `biopython>=1.83`.
- **scripts/train.py**: Now saves the 15% test split to `data/processed/test_subset.csv` automatically. Added Python `logging` (replaces bare `print`). Pre-creates `results/logs/` and `results/models/` dirs.
- **src/training/trainer.py**: Fixed `evaluation_strategy` → `eval_strategy` for transformers ≥4.41 compatibility.
- **scripts/evaluate.py**: Added Python `logging`. Updated help text to direct users to test split CSV.
- **README.md**: Updated evaluate step to use `test_subset.csv`, added compute requirements table.

### 6) What Is Left To Make It Fully Functional End-to-End
- Run real data preparation using the configured MGnify URLs.
- Run full training on real prepared CSV.
- Run real evaluation on test split and inspect class metrics.
- Run real inference on user-provided sequences.
- Optional hardening:
  - Add resume support for interrupted URL downloads (partial .part file detection).
  - Add integration test that executes one tiny real-data training cycle when files are present.
  - Add MLflow/W&B experiment tracking stub (replace `report_to=[]`).

### 7) Current Status
- Codebase setup: complete
- Tests and lint: complete
- Dataset identification: complete
- Bug fixes applied: complete (8 issues resolved)
- Real data download on your machine: pending
- Real model training/evaluation/inference run: pending
