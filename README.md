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

Make sure both CSV files are available locally before running the notebook.

**Preprocessing note:** The columns `frame.time_epoch` and `interval_start` are excluded from the second dataset to avoid the models learning capture-time information instead of actual traffic characteristics.

## Evaluation Approach

The notebook contains four analyses:

1. **Dataset 1 — Binary Classification:** Evaluation of the four classifiers on DDoS-SDN (2020).
2. **Dataset 2 — Binary Classification:** Evaluation on DDoS-SDN-Tree-MultiClass after combining attack classes into a single DDoS category. This allows comparison with Dataset 1.
3. **Dataset 2 — Multi-Class Classification:** A separate evaluation using the original class labels to distinguish the different traffic categories.
4. **Cross-dataset test:** Each model is trained on one dataset and tested on the other, using the 7 flow features that both datasets share and measure on the same scale.

In analyses 1–3, each dataset is preprocessed and divided into training and test partitions independently. Analysis 4 uses the same models and settings, but tests whether a model trained on one dataset still works on the other.

## Setup

Python 3.9–3.12 is recommended. Run from the repository root:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On macOS, if XGBoost reports a missing `libomp` library, install it with `brew install libomp` and retry.

## Running the Notebook

The full analysis is in:

```text
scripts/ddos_sdn_detection.ipynb
```

Open the notebook from the `scripts/` folder and run all cells. The first code cell switches the working directory to the repository root, so the datasets are read from `data/raw/`.

The notebook includes dataset inspection, preprocessing, model training, evaluation tables, visualizations, and the cross-dataset test (Section 5).

## Outputs

The notebook generates evaluation results and visualizations, including:

- Confusion matrices.
- Model performance comparisons.
- False-positive rate plots.
- ROC curves.
- Feature importance plots.
- Training and prediction time comparisons.
- Cross-dataset F1-scores and false-positive rates.

The figures are also saved as PNG files in the `images/` folder.

## Research Protocol

The model settings are fixed baselines, not tuned models, with random seed 42. The reported results were produced with scikit-learn 1.6.1 and XGBoost 2.1.4 (pinned in `requirements.txt`); other versions can change some scores slightly.

Results obtained from different datasets should be interpreted carefully because their feature sets, class distributions, and traffic characteristics differ. High scores on these datasets do not necessarily establish generalization to unseen captures or real controller workloads; the cross-dataset test in Section 5 of the notebook shows how much performance drops on another dataset.

## Layout

```text
scripts/
    ddos_sdn_detection.ipynb   Experimental notebook (all analyses)
    download_data.py           Download script for Dataset 1
data/raw/                      Local datasets (ignored)
images/                        Figures saved by the notebook
requirements.txt               Python dependencies
```

Raw datasets should not be committed to version control.
