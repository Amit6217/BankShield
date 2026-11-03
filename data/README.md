# BankShield Data Directory

## Structure

```
data/
├── raw/          # Original, unmodified datasets
├── processed/    # Cleaned, transformed datasets
└── README.md     # This file
```

## Dataset: PaySim Synthetic Financial Dataset

### Download Instructions

1. Visit: https://www.kaggle.com/datasets/ealaxi/paysim1
2. Download `PS_20174392719_1491204016261_log.csv`
3. Rename it to `paysim.csv`
4. Place it in `data/raw/paysim.csv`

### Alternative: Generate Sample Data

For development and testing without the full dataset:

```bash
python scripts/generate_sample_data.py
```

This creates a small synthetic dataset with similar structure at `data/raw/paysim.csv`.

### Data Files (Git-Ignored)

- `data/raw/*.csv` – Raw CSV files (not committed)
- `data/processed/*.csv` – Processed outputs (not committed)

> **Warning**: Never commit the full PaySim dataset to version control.
> The raw dataset is ~470MB and must be downloaded separately.
