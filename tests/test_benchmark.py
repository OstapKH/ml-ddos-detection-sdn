import json

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from sdn_ddos.benchmark import metrics, run
from sdn_ddos.data import load_dataset
from sdn_ddos.models import make_pipeline


def config():
    return {
        "name": "test", "synthetic": True, "seed": 42,
        "label_column": "Label", "label_mapping": {"0": 1, "1": 0},
        "files": [{"path": "traffic.csv", "protocol": "tcp"}],
        "prediction_repeats": 1,
    }


def test_attack_metrics_and_false_positive_denominator():
    scores = metrics([0, 0, 0, 1, 1], [0, 0, 1, 0, 1])
    assert scores["false_positive_rate"] == pytest.approx(1 / 3)
    assert scores["precision"] == 0.5
    assert scores["recall"] == 0.5
    assert scores["f1"] == 0.5
    assert metrics([1], [1])["false_positive_rate"] is None


def test_reversed_labels_duplicates_and_unknown_labels(tmp_path):
    path = tmp_path / "traffic.csv"
    pd.DataFrame({"feature": [1, 1, 2], "Label": [1, 1, 0]}).to_csv(path, index=False)
    X, y, meta, audit = load_dataset(config(), tmp_path)
    assert y.tolist() == [0, 1]
    assert audit["duplicates_removed"] == 1
    assert "Label" not in X
    assert meta.source_row.tolist() == [0, 2]
    pd.DataFrame({"feature": [1, 2], "Label": [1, 9]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Unknown/missing labels"):
        load_dataset(config(), tmp_path)


def test_conflicting_labels_fail(tmp_path):
    pd.DataFrame({"feature": [1, 1], "Label": [0, 1]}).to_csv(tmp_path / "traffic.csv", index=False)
    with pytest.raises(ValueError, match="conflicting labels"):
        load_dataset(config(), tmp_path)


def test_preprocessing_learns_only_training_values():
    X = pd.DataFrame({"rate": [1.0, 3.0, np.nan, 5.0], "protocol": ["tcp", "udp", "tcp", "udp"]})
    pipeline = make_pipeline(LogisticRegression())
    pipeline.fit(X, [0, 1, 0, 1])
    numeric = pipeline.named_steps["preprocess"].named_transformers_["numeric"]
    assert numeric.named_steps["impute"].statistics_.tolist() == [3.0]
    assert numeric.named_steps["scale"].mean_.tolist() == [3.0]
    pipeline.predict(pd.DataFrame({"rate": [100000.0], "protocol": ["icmp"]}))
    assert numeric.named_steps["scale"].mean_.tolist() == [3.0]


def test_all_models_share_reproducible_split_and_reports(tmp_path):
    settings = config()
    settings["files"] = []
    for index, protocol in enumerate(["tcp", "udp", "icmp"]):
        name = f"{protocol}.csv"
        pd.DataFrame({"feature": np.arange(40) + index * 100, "Label": np.tile([0, 1], 20)}).to_csv(tmp_path / name, index=False)
        settings["files"].append({"path": name, "protocol": protocol})
    first, second = tmp_path / "first", tmp_path / "second"
    rows = run(settings, tmp_path, first)
    run(settings, tmp_path, second)
    assert len(rows) == 16
    assert {row["subset"] for row in rows} == {"all", "tcp", "udp", "icmp"}
    assert all(row["tn"] + row["fp"] > 0 for row in rows)
    assert all(row["tp"] + row["fn"] > 0 for row in rows)
    assert (first / "split.csv").read_bytes() == (second / "split.csv").read_bytes()
    predictions = pd.read_csv(first / "predictions.csv")
    assert predictions[["logistic_regression", "decision_tree", "random_forest", "xgboost"]].notna().all().all()
    manifest = json.loads((first / "manifest.json").read_text(), parse_constant=lambda x: pytest.fail(x))
    assert manifest["status"] == "complete"
    assert "Synthetic smoke test" in (first / "report.md").read_text()
    with pytest.raises(ValueError, match="already exists"):
        run(config(), tmp_path, first)
