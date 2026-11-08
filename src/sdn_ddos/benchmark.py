"""Run a shared held-out split through four baseline classifiers."""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
import json
import math
from pathlib import Path
import platform
from time import perf_counter
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from .data import load_dataset
from .models import make_models, make_pipeline


def write_manifest(path, manifest):
    def clean(value):
        if isinstance(value, dict):
            return {key: clean(item) for key, item in value.items()}
        if isinstance(value, list):
            return [clean(item) for item in value]
        if isinstance(value, float) and not math.isfinite(value):
            return str(value)
        return value
    path.write_text(json.dumps(clean(manifest), indent=2, allow_nan=False) + "\n")


def metrics(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", pos_label=1, zero_division=0,
    )
    return {
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "false_positive_rate": float(fp / (fp + tn)) if fp + tn else None,
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "test_rows": len(y_true),
    }


def run(config, root, output):
    output = Path(output)
    # Exclusive creation prevents accidental replacement of a prior experiment.
    if output.exists():
        raise ValueError(f"Output already exists: {output}; choose a new --output")
    seed = int(config.get("seed", 42))
    repeats = int(config.get("prediction_repeats", 5))
    if repeats < 1:
        raise ValueError("prediction_repeats must be positive")
    X, y, meta, audit = load_dataset(config, root)
    strata = meta.protocol.astype(str) + ":" + y.astype(str)
    train, test = train_test_split(
        np.arange(len(y)), test_size=config.get("test_size", 0.2),
        random_state=seed, stratify=strata,
    )
    if set(strata.iloc[train]) != set(strata) or set(strata.iloc[test]) != set(strata):
        raise ValueError("Every protocol/class needs train and test samples; increase dataset size")
    output.mkdir(parents=True)
    assignments = meta.copy()
    assignments["label"] = y
    assignments["partition"] = "train"
    assignments.loc[test, "partition"] = "test"
    assignments.to_csv(output / "split.csv", index_label="row_id")
    manifest = {
        "status": "running", "created_utc": datetime.now(timezone.utc).isoformat(),
        "config": config, "data": audit, "feature_columns": list(X.columns),
        "train_rows": len(train), "test_rows": len(test),
        "python": platform.python_version(), "platform": platform.platform(),
        "processor": platform.processor(), "threads": 1,
        "versions": {name: version(name) for name in [
            "numpy", "pandas", "scipy", "scikit-learn", "xgboost", "threadpoolctl",
        ]},
        "models": {},
    }
    manifest_path = output / "manifest.json"
    write_manifest(manifest_path, manifest)
    results, predictions = [], meta.iloc[test].copy()
    predictions["row_id"] = test
    predictions["y_true"] = y.iloc[test].to_numpy()
    with threadpool_limits(limits=1):
        for name, model in make_models(seed).items():
            pipeline = make_pipeline(model)
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always", ConvergenceWarning)
                start = perf_counter()
                pipeline.fit(X.iloc[train], y.iloc[train])
                training_seconds = perf_counter() - start
            # Warm up once; median includes preprocessing and prediction.
            predicted = pipeline.predict(X.iloc[test])
            times = []
            for _ in range(repeats):
                start = perf_counter()
                pipeline.predict(X.iloc[test])
                times.append(perf_counter() - start)
            prediction_seconds = float(np.median(times))
            predictions[name] = predicted
            common = {
                "experiment": config["name"], "model": name,
                "training_seconds": training_seconds,
                "prediction_seconds": prediction_seconds,
                "prediction_microseconds_per_row": prediction_seconds * 1e6 / len(test),
            }
            results.append({**common, "subset": "all", **metrics(y.iloc[test], predicted)})
            protocols = meta.iloc[test].protocol
            if protocols.nunique() > 1:
                for protocol in sorted(protocols.unique()):
                    mask = (protocols == protocol).to_numpy()
                    # Subsets share the fitted pooled model. Timing is only for the full batch.
                    results.append({
                        "experiment": config["name"], "model": name, "subset": protocol,
                        **metrics(y.iloc[test].to_numpy()[mask], predicted[mask]),
                    })
            manifest["models"][name] = {
                "parameters": model.get_params(),
                "warnings": [str(item.message) for item in captured],
                "prediction_seconds_repeats": times,
            }
            print(f"{config['name']}: {name} complete", flush=True)
    pd.DataFrame(results).to_csv(output / "metrics.csv", index=False)
    predictions.to_csv(output / "predictions.csv", index=False)
    manifest["status"] = "complete"
    write_manifest(manifest_path, manifest)
    lines = [f"# {config['name']}", "", "Attack is the positive class (1).", ""]
    if config.get("synthetic", False):
        lines.extend(["**Synthetic smoke test only; these are not research results.**", ""])
    lines.extend([
        "| Model | Subset | Precision | Recall | F1 | FPR | Train (s) | Predict (s) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for row in results:
        def fmt(key):
            value = row.get(key)
            return "—" if value is None else f"{value:.4f}"
        lines.append(f"| {row['model']} | {row['subset']} | " + " | ".join(
            fmt(key) for key in ["precision", "recall", "f1", "false_positive_rate",
                                  "training_seconds", "prediction_seconds"]
        ) + " |")
    lines.extend(["", "Protocol rows use the pooled fitted model; timing applies to the full test batch.", ""])
    (output / "report.md").write_text("\n".join(lines))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Base directory for dataset paths")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(json.loads(args.config.read_text()), args.root, args.output)
    except (ValueError, FileNotFoundError) as exc:
        parser.exit(2, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
