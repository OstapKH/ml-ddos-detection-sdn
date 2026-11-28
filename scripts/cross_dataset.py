"""Cross-dataset test: train on one SDN dataset, test on the other (and vice versa).

Both datasets share 16 flow-statistic features. Identifier columns (src, dst, switch, dt, port_no)
are dropped because they describe the lab set-up, not the traffic. For each direction we report:
  - "same dataset": train on 80% of the source, test on its own held-out 20% (baseline on the same 16 features)
  - "other dataset": the same fitted model tested on ALL rows of the other dataset
The drop from the first to the second row is the generalisation gap.

Usage (from the repository root):
    python scripts/cross_dataset.py
    python scripts/cross_dataset.py --consistent-only --out results/cross_dataset_consistent
"""

import argparse
from pathlib import Path
import sys
from time import perf_counter
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from sdn_ddos.models import make_models, make_pipeline  # noqa: E402

D1 = "data/raw/ddos_sdn/dataset_sdn.csv"
D2 = "data/raw/ddos_sdn_tree_multiclass/DDoS-SDN-Tree-MultiClass.csv"
FEATURES = [
    "Pairflow", "Protocol", "bytecount", "byteperflow", "dur", "dur_nsec", "flows", "packetins",
    "pktperflow", "pktrate", "rx_bytes", "rx_kbps", "tot_dur", "tot_kbps", "tx_bytes", "tx_kbps",
]
# Shared features whose typical values are on the same scale in both datasets (median ratio < 5 on the
# real data). The other shared columns have the same name but are clearly measured differently.
CONSISTENT = ["Protocol", "bytecount", "dur", "dur_nsec", "flows", "pktperflow", "tx_bytes"]
PROTOCOL_NAMES = {"1": "ICMP", "6": "TCP", "17": "UDP", "1.0": "ICMP", "6.0": "TCP", "17.0": "UDP"}
SEED = 42


def load(path, name):
    frame = pd.read_csv(path, low_memory=False)
    frame.columns = frame.columns.str.strip()
    missing = [c for c in FEATURES + ["label"] if c not in frame]
    if missing:
        raise SystemExit(f"{name}: missing columns {missing}")
    frame = frame[FEATURES + ["label"]].replace([np.inf, -np.inf], np.nan)
    # Protocol may be a name (TCP) or an IP protocol number (6); use names in both datasets.
    protocol = frame["Protocol"].astype(str).str.strip()
    frame["Protocol"] = protocol.map(PROTOCOL_NAMES).fillna(protocol.str.upper())
    # Dataset 2: Normal = 0, Weak = 1, Strong = 2  ->  benign 0 / attack 1. Dataset 1 is already 0/1.
    frame["label"] = (pd.to_numeric(frame["label"], errors="coerce") > 0).astype(int)
    rows = len(frame)
    frame = frame.dropna().drop_duplicates()
    frame = frame.drop_duplicates(subset=FEATURES, keep=False)  # same features, different labels
    print(f"{name}: {rows:,} rows -> {len(frame):,} after removing missing, duplicate and conflicting rows; "
          f"attack share {frame.label.mean():.1%}; protocols {sorted(frame.Protocol.unique())}")
    return frame.reset_index(drop=True)


def unit_check(d1, d2):
    """Same name should mean same scale. Large median ratios are flagged for the report."""
    rows = []
    for column in FEATURES:
        if column == "Protocol":
            continue
        m1, m2 = d1[column].median(), d2[column].median()
        ratio = (max(m1, m2) / min(m1, m2)) if min(m1, m2) > 0 else np.nan
        rows.append({"feature": column, "median_d1": m1, "median_d2": m2, "max_d1": d1[column].max(),
                     "max_d2": d2[column].max(), "median_ratio": ratio,
                     "flag": "check" if (pd.notna(ratio) and ratio > 1000) else ""})
    return pd.DataFrame(rows)


def scores(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", pos_label=1, zero_division=0)
    return {"precision": precision, "recall": recall, "f1": f1,
            "fpr": fp / (fp + tn) if fp + tn else np.nan, "tn": tn, "fp": fp, "fn": fn, "tp": tp}


def direction(source, target, source_name, target_name):
    X, y = source[FEATURES], source["label"]
    train, test = train_test_split(np.arange(len(y)), test_size=0.2, random_state=SEED, stratify=y)
    rows = []
    for model_name, model in make_models(SEED).items():
        pipeline = make_pipeline(model)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            start = perf_counter()
            pipeline.fit(X.iloc[train], y.iloc[train])
            seconds = perf_counter() - start
        for test_name, X_test, y_test in [
            (f"same dataset ({source_name} test 20%)", X.iloc[test], y.iloc[test]),
            (f"other dataset (all of {target_name})", target[FEATURES], target["label"]),
        ]:
            rows.append({"trained_on": source_name, "tested_on": test_name, "model": model_name,
                         "train_seconds": seconds, **scores(y_test, pipeline.predict(X_test))})
        print(f"  {source_name} -> {target_name}: {model_name} done")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--d1", default=D1)
    parser.add_argument("--d2", default=D2)
    parser.add_argument("--out", type=Path, default=Path("results/cross_dataset"))
    parser.add_argument("--consistent-only", action="store_true",
                        help="use only the shared features that have the same scale in both datasets")
    args = parser.parse_args()
    global FEATURES
    if args.consistent_only:
        FEATURES = CONSISTENT
    d1, d2 = load(args.d1, "D1 DDoS-SDN"), load(args.d2, "D2 Tree-MultiClass")

    units = unit_check(d1, d2)
    results = pd.DataFrame(direction(d1, d2, "D1", "D2") + direction(d2, d1, "D2", "D1"))

    args.out.mkdir(parents=True, exist_ok=True)
    units.to_csv(args.out / "unit_check.csv", index=False)
    results.to_csv(args.out / "cross_dataset.csv", index=False)

    lines = ["# Cross-dataset test", "",
             f"Shared features ({len(FEATURES)}): {', '.join(FEATURES)}.",
             "Identifiers (src, dst, switch, dt, port_no) excluded. Attack = positive class. "
             "Scaler and encoder are fitted on the training data only. Seed 42.", "",
             "| Trained on | Tested on | Model | Precision | Recall | F1 | FPR |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for _, r in results.iterrows():
        lines.append(f"| {r.trained_on} | {r.tested_on} | {r.model} | {r.precision:.3f} | {r.recall:.3f} | "
                     f"{r.f1:.3f} | {r.fpr:.3f} |")
    flagged = units[units.flag == "check"].feature.tolist()
    lines += ["", "Feature scale check (median D1 vs D2): "
              + (f"very different scales for {', '.join(flagged)}; check units before interpreting."
                 if flagged else "no feature differs by more than 1000x in median."), ""]
    report = "\n".join(lines)
    (args.out / "report.md").write_text(report, encoding="utf-8")
    print("\n" + report)
    print(units.round(3).to_string(index=False))
    print(f"\nSaved to {args.out}/")


if __name__ == "__main__":
    main()
