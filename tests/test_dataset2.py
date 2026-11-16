"""Checks for the DDoS-SDN-Tree-MultiClass config and the conflicting-label policy."""

import json
from pathlib import Path

import pandas as pd
import pytest

from sdn_ddos.benchmark import run
from sdn_ddos.data import load_dataset

ROOT = Path(__file__).resolve().parents[1]


def tree_config():
    config = json.loads((ROOT / "configs" / "ddos_sdn_tree.json").read_text())
    config["files"] = [{"path": "tree.csv"}]  # tiny synthetic file instead of the real dataset
    return config


def test_weak_and_strong_become_attack_and_identifiers_are_dropped(tmp_path):
    pd.DataFrame({
        "src": ["10.0.0.1", "10.0.0.2", "10.0.0.3"], "switch": [1, 2, 3],
        "frame.time_epoch": [1.0, 2.0, 3.0], "pktrate": [5, 50, 500],
        "label": [0, 1, 2],  # Normal, Weak DDoS, Strong DDoS
    }).to_csv(tmp_path / "tree.csv", index=False)
    X, y, _, audit = load_dataset(tree_config(), tmp_path)
    assert y.tolist() == [0, 1, 1]
    assert list(X.columns) == ["pktrate"]
    assert audit["columns_dropped"] == ["frame.time_epoch", "src", "switch"]


def test_conflicting_rows_are_removed_and_counted(tmp_path):
    pd.DataFrame({"pktrate": [5, 5, 7, 9], "label": [0, 1, 0, 2]}).to_csv(tmp_path / "tree.csv", index=False)
    X, y, _, audit = load_dataset(tree_config(), tmp_path)
    assert X.pktrate.tolist() == [7, 9]
    assert audit["conflicting_rows_removed"] == 2
    config = tree_config()
    config["on_conflict"] = "error"  # the default for other configs
    with pytest.raises(ValueError, match="conflicting labels"):
        load_dataset(config, tmp_path)


def test_benchmark_runs_end_to_end_on_tree_config(tmp_path):
    rows = 120
    pd.DataFrame({
        "pktrate": list(range(rows)), "bytecount": [i * 3 for i in range(rows)],
        "label": [i % 3 for i in range(rows)],
    }).to_csv(tmp_path / "tree.csv", index=False)
    config = tree_config()
    config["prediction_repeats"] = 1
    results = run(config, tmp_path, tmp_path / "out")
    assert {r["model"] for r in results} == {"logistic_regression", "decision_tree", "random_forest", "xgboost"}
    assert (tmp_path / "out" / "report.md").exists()
