# Machine Learning-Based DDoS Detection in SDN

This project compares **Logistic Regression, Decision Tree, Random Forest, and XGBoost** for detecting Distributed Denial of Service (DDoS) attacks in Software-Defined Networking (SDN) environments.

Group 6 research project evaluating four machine learning classifiers using network traffic datasets. The project focuses on attack detection performance, including precision, recall, F1-score, false-positive rate, ROC-AUC, training time, and prediction time.

## Datasets

The project uses two datasets:

- **DDoS-SDN (2020):** The first dataset, used for binary classification of network traffic into Benign and DDoS classes.
- **DDoS-SDN-Tree-MultiClass (Mendeley):** The second dataset, which supports multi-class classification. It is also converted into a binary classification problem by grouping all attack classes into a single DDoS class, allowing comparison with the first dataset.

### Dataset Download

**Dataset 1 — DDoS-SDN (2020)**

The original dataset can be downloaded using the provided script:

```bash
python scripts/download_data.py ddos_sdn
```

**Dataset 2 — DDoS-SDN-Tree-MultiClass (Mendeley)**

This dataset must be downloaded manually because direct automated downloading through `urlopen` is currently blocked by Mendeley Data's anti-bot protections and authentication redirects.

1. Open the [official Mendeley Data page](https://data.mendeley.com/datasets/8rngxmn7dz/1).
2. Download the dataset archive.
3. Extract the archive.
4. Place the CSV file in the following directory:

```text
data/raw/ddos_sdn_tree_multiclass/
```

Make sure the CSV file is available locally before running the notebook or preprocessing and training pipelines.

**Preprocessing note:** The columns `frame.time_epoch` and `interval_start` are excluded from the second dataset to avoid the models learning capture-time information instead of actual traffic characteristics.

Further information about dataset sources and provenance is available in [dataset sources](docs/datasets.md).

## Evaluation Approach

The project includes three analyses:

1. **Dataset 1 — Binary Classification:** Evaluation of the four classifiers on DDoS-SDN (2020).
2. **Dataset 2 — Binary Classification:** Evaluation on DDoS-SDN-Tree-MultiClass after combining attack classes into a single DDoS category. This allows comparison with Dataset 1.
3. **Dataset 2 — Multi-Class Classification:** A separate evaluation using the original class labels to distinguish the different traffic categories.

Each dataset is preprocessed and divided into training and test partitions independently. The binary comparison therefore evaluates performance within each dataset; it does not represent cross-dataset training or generalization.

## Quick Start

Python 3.9–3.12 is recommended for these pinned dependencies. Run from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m pytest -q
```

On macOS, if XGBoost reports a missing `libomp` library, install it with `brew install libomp` and retry.

## Running the Benchmark (both datasets)

Each dataset has a config in `configs/`. One command trains and evaluates the four models on a shared 80/20 split:

```bash
sdn-benchmark --config configs/ddos_sdn.json      --output results/d1
sdn-benchmark --config configs/ddos_sdn_tree.json --output results/d2
```

`configs/ddos_sdn_tree.json` maps Normal (0) to benign and Weak (1) / Strong (2) DDoS to attack, drops the time columns requested by the supervisor and the host/switch identifier columns (as `configs/ddos_sdn.json` does for dataset 1), and removes rows whose identical features appear with conflicting labels (the count is saved in `manifest.json`).

Draw the comparison figures (needs `pip install -e '.[plots]'`):

```bash
python scripts/make_figures.py --out figures \
    --run "DDoS-SDN (2020)=results/d1" \
    --run "DDoS-SDN-Tree-MultiClass=results/d2"
```

This writes `figures/f1.png`, `figures/fpr.png` and `figures/timing.png`.

## Running the Notebook

The main experimental analysis is available in:

```text
scripts/ddos_sdn_detection.ipynb
```

The notebook includes dataset inspection, preprocessing, model training, evaluation tables, and visualizations.

Make sure the datasets are available in the expected local paths before running the corresponding notebook cells.

## Outputs

The notebook generates evaluation results and visualizations, including:

- Confusion matrices.
- Model performance comparisons.
- False-positive rate plots.
- ROC curves.
- Feature importance plots.
- Training and prediction time comparisons.

The binary analysis compares the two datasets using the same four classifiers. The multi-class analysis is performed separately on the original labels of the second dataset.

## Research Protocol

The initial model settings are fixed baselines, not tuned models. Each dataset is evaluated independently using its own training/test split.

Results obtained from different datasets should be interpreted carefully because their feature sets, class distributions, and traffic characteristics may differ. High scores on these datasets do not necessarily establish generalization to unseen captures or real controller workloads.

For further details about the evaluation methodology and its limitations, see [methodology.md](docs/methodology.md).

## Layout

```text
configs/                 Dataset-specific paths, labels, and excluded columns
src/sdn_ddos/            Loading, preprocessing, classifiers, evaluation CLI
scripts/                 Download scripts and experimental notebook
    ddos_sdn_detection.ipynb
tests/                   Metric, leakage, label, and integration checks
docs/                    Dataset provenance and experimental protocol
data/raw/                Local datasets (ignored)
results/                 Local experiment outputs (ignored)
```

Raw datasets and generated experiment outputs should not be committed to version control unless explicitly required.