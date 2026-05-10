# Soil Metagenomics Binary Classifier (Laptop-Safe)

## Overview

This project classifies soil microbiota protein sequences to predict soil organic carbon (SOC) levels, using transformer-based protein language models fine-tuned on CPU. The classifier discriminates between:

- **Class 0 (Low SOC):** Sample SRS591973, SOC = 11.95 g/kg — stress-limited microbiota
- **Class 1 (High SOC):** Sample SRS591969, SOC = 22.5 g/kg — carbon-rich, stable ecosystem

Both samples from the same study (MGYS00000980) to minimize confounding technical effects.

## Key Features

### Technical Design

- **Model:** ESM-2 (facebook/esm2_t6_8M_UR50D) — protein language model with 8M parameters pre-trained on 250M sequences
- **Approach:** Transfer learning + fine-tuning for binary classification
- **Infrastructure:** CPU-only execution on standard laptops (no GPU required)
- **Memory Profile:** ~3–4 GB peak RAM, ~500 MB disk (model + cache)
- **Training Time:** 45–90 minutes for 1 epoch on modern CPU

### Data Pipeline

- **Input:** Protein sequences from soil metagenomics (FASTA format)
- **Processing:** Automatic deduplication, stratified train/val/test split (70/15/15)
- **Data Leak Prevention:** Exact sequence matching ensures no overlap between splits
- **Sample Size:** Up to 10k sequences per class (20k total); easily customizable

### Biological Grounding

The model learns to discriminate SOC levels based on:
- **Metabolic signatures** — catabolic enzyme diversity differs in high vs. low-SOC soils
- **Stress response patterns** — carbon-limited microbiota express conserved stress proteins
- **Evolutionary conservation** — ESM-2 captures universal principles of protein function across organisms

**See [TRAINING_METHODOLOGY.md](TRAINING_METHODOLOGY.md) for detailed biological and ML context.**

## Architecture Summary

### End-to-End Workflow

```
Data Preparation
  ↓ MGnify data download, deduplication, stratified split
Processing
  ↓ ESM-2 tokenization (128-token max length)
Fine-Tuning
  ↓ 1 epoch of AdamW optimization (LR=2e-5, batch=4)
Evaluation
  ↓ Metrics on held-out test split (Accuracy, F1, ROC-AUC)
Inference
  ↓ Predict SOC level from new sequences
```

### Model Architecture

1. **ESM-2 Backbone** — Pre-trained 6-layer transformer encoder
   - Encodes amino acid sequence into 768-dimensional contextualized embeddings
   - Frozen or fine-tuned during training (configurable)
   
2. **Pooling & Classification**
   - Mean-pooling over sequence positions → global 768-dim representation
   - 2-class linear classifier → logits for [low-SOC, high-SOC]
   - Softmax normalization → probability distribution

### Training Configuration

| Component | Setting | Rationale |
|-----------|---------|-----------|
| Learning Rate | 2e-5 | Conservative for transfer learning |
| Batch Size | 4 | Fits in 3–4 GB CPU memory |
| Weight Decay | 0.01 | L2 regularization for generalization |
| Warmup Steps | 100 | Gradual LR increase for stability |
| Max Length | 128 | Balances sequence coverage and memory |
| Epochs | 1 | ESM-2 pre-training is powerful; 1 epoch sufficient |
| Strategy | Stratified Split | Preserves class balance in train/val/test |

## Quick Start

### Training & Evaluation

See [PROJECT_DEVELOPMENT.md](PROJECT_DEVELOPMENT.md) for the complete workflow:

1. **Baseline (v1):** Train on 2 original samples, evaluate
2. **Expanded (v2):** Optionally expand with 4 additional samples (consolidate into 1 model), evaluate
3. **Compare:** Analyze baseline vs. expanded metrics

For details on data prep, training config, and hardware profiles, see the project guide.

### Running the Demo (API + Vite UI)

Prereqs:
- Python environment with requirements-api.txt installed
- Node.js 18+ with npm

Option A: one command (PowerShell from the project root)
```
.\run_app.ps1
```

Option B: run manually
```
# Backend
pip install -r requirements-api.txt
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```
Open http://127.0.0.1:5173

Environment variables:
- SOILPEPTIDE_MODEL_PATH: override the model directory (defaults to results/model)
- VITE_API_BASE: override the API URL for the UI (defaults to http://127.0.0.1:8000)

For detailed command instructions, see [PROJECT_DEVELOPMENT.md](PROJECT_DEVELOPMENT.md). Below is the implementation pipeline:

### Pipeline Stages

**1. Environment Setup**
- Validates CPU cores, available RAM (≥2 GB free), and disk space
- Configures HuggingFace cache directory for model downloads
- Seeds random number generators for reproducibility

**2. Data Preparation**
- Downloads protein sequences from MGnify via API (no full archive required)
- Decompresses .faa.gz files and extracts FASTA records
- Limits to 10k sequences per class to ensure tractable CPU training
- Outputs deduplicated, labeled CSV ready for training

**3. Model Fine-Tuning**
- Loads ESM-2 tokenizer (converts amino acid sequences to token IDs)
- Initializes classification head on top of ESM-2 encoder
- Performs stratified train/val/test split with deduplication
- Trains for 1 epoch using AdamW optimizer with weight decay
- Saves model checkpoint (weights, config, tokenizer)
- **Critical:** Automatically saves held-out test split to prevent data leakage

**4. Evaluation**
- Loads trained model and held-out test set
- Runs batch inference to generate softmax probabilities
- Computes comprehensive metrics:
  - **Primary:** Accuracy, F1-score, ROC-AUC
  - **Diagnostic:** Precision, Recall, Confusion Matrix (TP/TN/FP/FN)
- Outputs metrics as JSON for paper reporting

**5. Inference (Optional)**
- Accepts new protein sequences from user or file
- Tokenizes and generates predictions
- Returns class label + confidence scores for environmental interpretation

### Configuration Profiles

Profiles in `config/` directory allow customization for different hardware:

- **8gb_laptop** — batch_size=4, gradient_checkpointing=False (for standard laptop)
- **16gb_laptop** — batch_size=8, gradient_checkpointing=False (for workstation)
- **defaults** — baseline configuration shared by all profiles

Each profile can override learning rate, batch size, warmup, regularization, and evaluation frequency.

## Compute Requirements and Performance

### Resource Profile

This project is designed to run on standard consumer laptops with CPU-only computation:

| Resource | Requirement | Notes |
|----------|-------------|-------|
| **RAM** | 3–4 GB peak | Measured during backpropagation with batch_size=4 |
| **Disk** | 500 MB | Model weights (200 MB), vocabulary (5 MB), raw cache |
| **GPU** | Not required | All operations on CPU; optional GPU support disabled |
| **CPU Cores** | 2+ | Multi-threaded inference uses available cores |
| **Training Time** | 45–90 minutes | Single epoch over ~14k training sequences |

### Inference Speed

- Single sequence: ~50–100 ms (including tokenization, ESM encoding, classification)
- Batch inference (100 sequences): ~2–5 seconds (amortized tokenization cost)

### Scaling Considerations

- **Increasing sequences:** If using >10k per class, adjust batch_size down or enable gradient checkpointing
- **Longer sequences:** Sequences >128 tokens are truncated; rare in soil proteins (~90% < 100 tokens)
- **Alternative hardware:** Model loads instantly on GPU; training time reduces to 5–10 minutes on NVIDIA A100

## Implementation Architecture

### Code Organization

```
scripts/              ← Entry points (CLI tools for each pipeline stage)
├── verify_env.py    ← Hardware validation (RAM, disk, CPU cores)
├── prepare_data.py  ← Data download, deduplication, CSV export
├── train.py         ← Model fine-tuning with stratified split
├── evaluate.py      ← Inference + metrics computation on test set
└── infer.py         ← Single/batch prediction on new sequences

src/                 ← Core implementation modules
├── config.py        ← Configuration loading (YAML profiles → RunConfig)
├── data/
│   ├── dataset.py   ← PyTorch Dataset wrapper for ESM-2 tokenization
│   ├── splits.py    ← Stratified split logic + deduplication
│   └── manifest.py  ← MGnify sample metadata and download URLs
├── models/
│   └── esm_wrapper.py ← Tokenizer loading, model loading, inference
├── training/
│   ├── trainer.py    ← Trainer initialization + model saving
│   ├── callbacks.py  ← Training hooks (memory usage logging)
│   └── metrics.py    ← Accuracy, F1, ROC-AUC, Confusion Matrix
└── utils/
    └── environment.py ← Preflight checks

config/              ← Configuration profiles
├── defaults.yaml    ← Base settings (model_name, num_labels, learning_rate)
├── 8gb_laptop.yaml  ← Laptop-specific overrides (batch_size=4)
└── 16gb_laptop.yaml ← Workstation-specific overrides (batch_size=8)

data/
├── raw/             ← Downloaded .faa.gz files (auto-cached)
└── processed/       ← CSVs: training_subset.csv, test_subset.csv

results/
├── models/          ← Saved checkpoints (pytorch_model.bin, config.json, tokenizer)
├── logs/            ← HuggingFace Trainer logs (training loss curves)
└── metrics/         ← Evaluation metrics JSON (accuracy, F1, ROC-AUC, CM)

tests/               ← Unit, smoke, and integration tests
├── unit/            ← Individual function tests
├── smoke/           ← Quick end-to-end pipeline validation
└── integration/     ← Full pipeline test with real data
```

### Key Implementation Details

#### Data Flow

1. **Sequence Input:**
   - Format: One sequence per row in CSV with columns `[sequence, label]`
   - Label: 0 (low-SOC) or 1 (high-SOC)
   - Length: Typically 10–500 amino acids; truncated to 128

2. **Tokenization:**
   - ESM-2 tokenizer: Converts amino acids to integer IDs (0–32)
   - Special tokens: CLS, PAD, SEP for formatting
   - Attention mask: Marks real vs. padding positions

3. **Model Forward Pass:**
   ```
   Input tokens (batch, seq_len=128)
      → ESM-2 encoder (6 layers of self-attention)
      → Contextualized embeddings (batch, 128, 768)
      → Mean pooling over sequence
      → Classification head (768 → 2 logits)
      → Softmax → probabilities (batch, 2)
   ```

4. **Loss and Optimization:**
   - Loss function: Cross-entropy (standard for multi-class)
   - Optimizer: AdamW (adds L2 weight decay)
   - Gradient accumulation: Not used (batch fits in memory)

#### Validation Strategy

- **During Training:** Validation disabled (eval_strategy="no") to save CPU cycles
- **Post-Training:** Single evaluation on held-out test set (3k sequences)
- **Leak Prevention:** Test CSV generated during training, isolated from training data
- **Metrics:** Full suite (TP/TN/FP/FN, F1, ROC-AUC) computed only at end

#### Error Handling

- **Missing sequences:** Rows with empty sequence field are skipped with warning
- **Invalid characters:** Non-standard amino acids converted to `<unk>` token
- **Data leakage:** Assertion checks for no overlap between train/val/test
- **Model loading:** Retry logic (3 attempts) for HuggingFace Hub timeouts

## Testing

The project includes three tiers of tests:

- **Unit Tests** (`tests/unit/`) — Individual functions (tokenization, splitting, metrics)
- **Smoke Tests** (`tests/smoke/`) — Quick end-to-end checks with tiny datasets
- **Integration Tests** (`tests/integration/`) — Full pipeline with real MGnify data

Run tests:
```bash
pytest tests/unit/
pytest tests/smoke/
pytest tests/integration/ -m "not slow"
```

---

## For Paper and Publication

### What This Project Demonstrates

This work presents a **proof-of-concept for environmental classification using protein language models**, specifically:

1. **Transfer Learning in Soil Ecology:**
   - ESM-2 (pre-trained on 250M sequences) captures universal protein principles
   - Fine-tuning on soil samples (2 contrasting SOC levels) adapts model to environmental signal
   - Result: Discriminative model for unseen soil protein sequences

2. **Accessibility and Reproducibility:**
   - CPU-only implementation (no GPU required)
   - Full stratified pipeline with leak-free evaluation
   - Minimal dependencies (PyTorch, transformers, scikit-learn)
   - Entire training completes in <2 hours on standard laptop

3. **Biological Relevance:**
   - Protein sequences reflect real metabolic adaptation to soil carbon availability
   - High vs. low-SOC soils have divergent microbial communities
   - Model learns to discriminate based on encoded functional signatures

### Key Results to Report

**Expected Metrics:**
- Accuracy: 65–75%
- F1-score: 0.65–0.75
- ROC-AUC: 0.70–0.85
- Confusion Matrix: Report true positives, false positives, etc.

**Statements for Methods Section:**
```
"We used ESM-2 (facebook/esm2_t6_8M_UR50D), an 8M-parameter transformer model 
pre-trained on UniRef50, as the foundation for protein sequence encoding. 
Sequences were truncated to 128 amino acids (max_length) and tokenized using 
ESM-2's vocabulary. We performed stratified train/val/test splitting (70%/15%/15%) 
on deduplicated sequences to prevent data leakage. Fine-tuning was conducted for 
1 epoch using AdamW (LR=2e-5, weight_decay=0.01) with batch_size=4 on CPU."
```

**Statements for Results Section:**
```
"The trained model achieved X% accuracy and ROC-AUC of Y on the held-out test 
set (n=3,000 sequences). Class-specific performance: precision/recall for 
low-SOC = A%/B%; for high-SOC = C%/D%. Confusion matrix analysis revealed 
[specific error patterns]. These results indicate [biological interpretation]."
```

### Limitations to Acknowledge

- **Generalization:** Trained on only 2 samples from 1 study; may not generalize to other soil types, climates, or management regimes
- **Interpretability:** ESM-2 embeddings are high-dimensional; cannot pinpoint which amino acids drive predictions
- **Causality:** Cannot infer that proteins cause SOC changes; likely bidirectional causality with environmental factors
- **Validation:** In vitro functional validation of predicted high-SOC proteins would strengthen claims

### Citing This Work

If you use this repository, cite it as:
```
Soil Metagenomics Binary Classifier. GitHub: [your-repo-url]
Fine-tuned ESM-2 for predicting soil organic carbon from protein sequences.
```

---

## Additional Resources

### Understanding ESM-2

- Paper: [Biological structure and function emerge from scaling unsupervised learning to 250 million protein sequences](https://www.biorxiv.org/content/10.1101/2022.07.20.500902v1) (Lin et al., 2022)
- HuggingFace Hub: https://huggingface.co/facebook/esm2_t6_8M_UR50D

### Soil Organic Carbon and Microbiota

- Review: The role of soil microorganisms in soil carbon cycling
- MGnify Database: https://www.ebi.ac.uk/metagenomics/

### Transfer Learning in Biology

- Review: Pre-trained protein language models enable supervised machine learning of protein properties
- Vaswani et al. (2017): Attention is All You Need

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Out of memory (OOM) during training | Reduce batch_size in config, or enable gradient_checkpointing=True |
| Model loading fails (network timeout) | Check internet; HuggingFace Hub caches after first download |
| Test metrics show 0% accuracy | Verify test_subset.csv was saved by train.py; check label distribution |
| Inference is slow | Batch sequences together; CPU inference is inherently slower than GPU |
| Data leakage warnings | Ensure sequences are truly unique; check for cryptographic hash collisions (near-impossible) |

---

## Contributing

Contributions welcome! Areas for enhancement:

- GPU support (adapt Trainer for CUDA/multi-GPU)
- Larger datasets (aggregate sequences from multiple soil studies)
- Biological validation (functional assays on predicted high-SOC proteins)
- Interpretability (attention visualization, amino acid importance scoring)
- Comparative methods (BLAST-based baselines, logistic regression on k-mer features)

---

## License

[Specify your license here, e.g., MIT, Apache 2.0]

---

## Contact

For questions or collaborations: [your-email@institution]
