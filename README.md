# Machine Learning-Based DDoS Detection in SDN

Compare **Logistic Regression, Decision Tree, Random Forest, and XGBoost** on shared training/test partitions. Evaluate attack precision, recall, F1-score, false-positive rate, training time, and prediction time.

Group 6 research project comparing four classifiers for offline DDoS detection. The original SDN dataset can be downloaded publicly. HLD-DDoSDN configurations are provided, but its official files currently require access. LR-HR DDoS 2024 is supported as an additional binary classification dataset; its public CSV lacks the annotations needed for separate high-rate and low-rate evaluation. See [dataset sources](docs/datasets.md).

## Quick start

Python 3.9–3.12 is recommended for these pinned dependencies. Run from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
python -m pytest -q
```

On macOS, if XGBoost reports a missing `libomp` library, install it with `brew install libomp` and retry. No controller, Mininet, or attack-generation tools are required.

Download and run the original dataset:

```bash
python scripts/download_data.py ddos_sdn
sdn-benchmark --config configs/ddos_sdn.json --output results/ddos_sdn_run1
```

The downloader refuses to replace existing data. If the dataset is already present locally, skip the download command. Each experiment also needs a new output directory.

Run the available fallback:

```bash
python scripts/download_data.py lr_hr_2024
sdn-benchmark --config configs/lr_hr_2024.json --output results/lr_hr_run1
```

Test the full pipeline without any downloads:

```bash
python scripts/make_demo.py
sdn-benchmark --config data/demo/config.json --output results/demo_run1
```

Demo data and reports are explicitly marked synthetic and must not be used as project findings.

## Required HLD experiments

After obtaining and checking the six official binary CSVs, place them under `data/raw/hld_ddosdn/` as described in [datasets.md](docs/datasets.md), then run:

```bash
sdn-benchmark --config configs/hld_high.json --output results/hld_high_run1
sdn-benchmark --config configs/hld_low.json --output results/hld_low_run1
```

These are two independent experiments: each pools the three protocol scenarios at one rate, trains four models on the same split, and reports pooled and per-protocol test metrics. Protocol subsets reuse that rate's pooled fitted model. High-rate and low-rate training partitions are separate. No cross-dataset transfer is claimed.

## Outputs

Each output directory contains:

- `report.md`: readable model comparison.
- `metrics.csv`: required metrics, confusion counts, and full-batch timing.
- `predictions.csv`: held-out labels and all four models' predictions.
- `split.csv`: common train/test assignment with source files and CSV row positions.
- `manifest.json`: configuration, input SHA-256 hashes, versions, feature names, model parameters, timing repeats, and fit warnings.

Raw data and experiment outputs are excluded from version control. Dataset sources and references are listed in [datasets.md](docs/datasets.md).

## Research protocol

Use [methodology.md](docs/methodology.md) for the evaluation definitions and limitations. The initial settings are fixed baselines, not tuned models. A single split is suitable for checking the base; final conclusions should include multiple predeclared seeds and uncertainty estimates. High scores on emulated traffic do not establish generalization to new captures or real controller workloads.

## Layout

```text
configs/             Dataset-specific paths, labels, and excluded columns
src/sdn_ddos/        Loading, preprocessing, classifiers, evaluation CLI
scripts/             Public downloads and synthetic smoke data
tests/               Metric, leakage, label, and integration checks
docs/                Dataset provenance and experimental protocol
data/raw/            Local datasets (ignored)
results/             Local experiment outputs (ignored)
```
