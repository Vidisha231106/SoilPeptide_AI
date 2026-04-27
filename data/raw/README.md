# Raw Data — Download Instructions

This directory holds the raw protein FASTA files used for training.
**These files are NOT committed to git** (they are large binary files).
Follow the steps below to reproduce the dataset locally.

---

## Required Files

| File (after download + rename) | Class | Label | MGnify Sample ID | Run Accession |
|---|---|---|---|---|
| `SRR1238324_MERGED_FASTQ_CDS.faa` | Low SOC | 0 | SRS591973 | SRR1238324 |
| `SRR1238275_MERGED_FASTQ_CDS.faa` | High SOC | 1 | SRS591969 | SRR1238275 |

---

## Step 1 — Download the files

Download the two CDS predicted-protein FASTA files from the MGnify FTP:

**Low SOC sample (Class 0 — SRR1238324):**
```
https://www.ebi.ac.uk/metagenomics/api/v1/analyses/MGYA00149063/downloads
```
Direct file (Pipeline 5.0, CDS predicted proteins):
```
https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/SRR1238324/functional-annotation/stats/SRR1238324_MERGED_FASTQ_CDS.faa
```

**High SOC sample (Class 1 — SRR1238275):**
```
https://www.ebi.ac.uk/metagenomics/api/v1/analyses/MGYA00149059/downloads
```
Direct file:
```
https://ftp.ebi.ac.uk/pub/databases/metagenomics/results/studies/MGYS00006212/pipelines/5.0/analyses/SRR1238275/functional-annotation/stats/SRR1238275_MERGED_FASTQ_CDS.faa
```

Save both files directly into this `data/raw/` directory.

---

## Step 2 — Compress to .faa.gz

The pipeline expects gzip-compressed files. Run this Python command **from the project root**:

```python
python -c "
import gzip, shutil
files = [
    'data/raw/SRR1238324_MERGED_FASTQ_CDS.faa',
    'data/raw/SRR1238275_MERGED_FASTQ_CDS.faa',
]
for f in files:
    with open(f, 'rb') as f_in, gzip.open(f + '.gz', 'wb') as f_out:
        shutil.copyfileobj(f_in, f_out)
    print(f'Compressed: {f} -> {f}.gz')
"
```

After compression, both `.faa` and `.faa.gz` will be present.
The pipeline uses the `.faa.gz` versions. The originals can be kept or deleted.

---

## Source Study

- **MGnify Study:** [MGYS00006212](https://www.ebi.ac.uk/metagenomics/studies/MGYS00006212)
- **Pipeline version:** 5.0
- **Data type:** Predicted coding sequences (CDS), translated to amino acid FASTA
- **SOC labels** are derived from the study's sample metadata (soil organic carbon measurements)

---

## Adding More Samples

See `docs/data_roadmap.md` for the full guide on selecting and adding additional
biological replicates to improve model performance.
