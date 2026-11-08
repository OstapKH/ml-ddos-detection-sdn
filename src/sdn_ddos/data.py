"""Strict CSV loading and explicit normalization to benign=0, attack=1."""

from pathlib import Path
import hashlib

import numpy as np
import pandas as pd


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_dataset(config, root):
    frames, targets, metadata, sources = [], [], [], []
    expected = None
    mapping = {str(k).strip(): int(v) for k, v in config["label_mapping"].items()}
    if set(mapping.values()) != {0, 1}:
        raise ValueError("label_mapping must map benign to 0 and attacks to 1")
    for source in config["files"]:
        path = Path(root) / source["path"]
        if not path.is_file():
            raise ValueError(f"Missing dataset: {path}. See docs/datasets.md")
        frame = pd.read_csv(path, **config.get("read_csv", {}))
        frame.columns = frame.columns.str.strip()
        if frame.columns.duplicated().any():
            raise ValueError(f"Duplicate column names in {path}")
        label = config["label_column"]
        if label == "__last__":
            label = frame.columns[-1]
        if label not in frame:
            raise ValueError(f"Missing label column {label!r} in {path}")
        raw = frame.pop(label).astype("string").str.strip()
        y = raw.map(mapping)
        if y.isna().any():
            raise ValueError(f"Unknown/missing labels in {path}: {raw[y.isna()].unique().tolist()}")
        frame = frame.drop(columns=config.get("drop_columns", []), errors="ignore")
        # Never learn export row indices. Other identifiers are configured explicitly.
        frame = frame.loc[:, ~frame.columns.str.match(r"^Unnamed:")]
        if frame.empty:
            raise ValueError("No feature rows or columns remain")
        if expected is None:
            expected = list(frame.columns)
        if set(frame.columns) != set(expected):
            raise ValueError(f"Feature schema differs in {path}; align the CSV exports first")
        frame = frame[expected].replace([np.inf, -np.inf], np.nan)
        frames.append(frame)
        targets.append(y.astype(int))
        metadata.append(pd.DataFrame({
            "source": source["path"],
            "source_row": np.arange(len(frame)),
            "protocol": source.get("protocol", "all"),
        }))
        sources.append({"path": source["path"], "sha256": sha256(path), "rows": len(frame)})
    X = pd.concat(frames, ignore_index=True)
    y = pd.concat(targets, ignore_index=True)
    meta = pd.concat(metadata, ignore_index=True)
    # Identical feature vectors must never appear on both sides of the split.
    fingerprints = pd.util.hash_pandas_object(X, index=False)
    if pd.DataFrame({"hash": fingerprints, "label": y}).groupby("hash").label.nunique().gt(1).any():
        raise ValueError("Identical feature vectors have conflicting labels; inspect the source data")
    keep = ~fingerprints.duplicated()
    removed = int((~keep).sum())
    X, y, meta = (obj.loc[keep].reset_index(drop=True) for obj in (X, y, meta))
    if set(y.unique()) != {0, 1}:
        raise ValueError("Both normal and attack traffic are required")
    return X, y, meta, {"sources": sources, "duplicates_removed": removed}
