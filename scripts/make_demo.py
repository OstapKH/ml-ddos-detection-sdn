"""Generate clearly marked synthetic CSVs to verify the pipeline without downloads."""

import json
from pathlib import Path

import numpy as np
import pandas as pd


def main():
    root = Path(__file__).resolve().parents[1]
    folder = root / "data" / "demo"
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    for protocol in ["tcp", "udp", "icmp"]:
        label = np.tile([0, 1], 100)
        pd.DataFrame({
            "packet_rate": rng.lognormal(3 + label, 0.8),
            "duration": rng.uniform(0.1, 10, len(label)),
            "bytes": rng.integers(40, 50000, len(label)),
            "Label": 1 - label,
        }).to_csv(folder / f"{protocol}.csv", index=False)
    config = {
        "name": "synthetic_smoke_test", "synthetic": True,
        "seed": 42, "test_size": 0.2, "prediction_repeats": 3,
        "label_column": "Label", "label_mapping": {"0": 1, "1": 0},
        "files": [{"path": f"data/demo/{p}.csv", "protocol": p} for p in ["tcp", "udp", "icmp"]],
    }
    (folder / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    print("Created data/demo/config.json (synthetic only)")


if __name__ == "__main__":
    main()
