# Datasets and provenance

Access checked on 2026-11-08. Raw data are not redistributed in this repository. Respect each source's terms and cite the dataset creators in the project report.

## DDoS Attack SDN

The supplied [reference repository](https://github.com/Kundan1976/ddos-detection-catboost) identifies [this Kaggle dataset](https://www.kaggle.com/datasets/aikenkazin/ddos-sdn-dataset). Its public download succeeds using a GET request (a HEAD request returned 404 during checking).

```bash
python scripts/download_data.py ddos_sdn
```

Expected CSV: `data/raw/ddos_sdn/dataset_sdn.csv`. Verified locally: 104,345 rows, 23 columns; target `label`, 0=benign and 1=attack. Headers include `pktcount`, `bytecount`, `dur`, `flows`, `Protocol`, and `pktrate`. The run manifest records the exact CSV checksum. This dataset's attack samples are not automatically assigned a high/low-rate label.

## HLD-DDoSDN — required, access currently blocked

Primary sources: [author's dataset page](https://sites.google.com/view/hld-ddosdn-datasets/home) and [Bahashwan et al. (2024), PLOS ONE](https://doi.org/10.1371/journal.pone.0297548).

The author describes 71 features plus a final class column. Binary exports use 1=normal and 0=malicious; multiclass exports use 0=normal, 1=ICMP, 2=TCP, 3=UDP. These conventions are different. The supplied configurations use binary mapping only and deliberately fail on unexpected values.

All six links below were checked against the author's page. Standard Drive downloads and direct usercontent endpoints require sign-in, and access is restricted. Downloading these files requires permission from the dataset owner.

| Scenario | Official file | Local binary CSV name |
| --- | --- | --- |
| High-rate ICMP | [Drive](https://drive.google.com/file/d/1AYo1X9pv0lHbMT7oIYaHNxEnzSYD4wY4/view) | `high_icmp.csv` |
| Low-rate ICMP | [Drive](https://drive.google.com/file/d/1KEB8wLIDSFGBtd3GGfd26jUInrPQni06/view) | `low_icmp.csv` |
| High-rate UDP | [Drive](https://drive.google.com/file/d/1tT8DoUriCV2sWRRNfFXjFue71cUdR4vi/view) | `high_udp.csv` |
| Low-rate UDP | [Drive](https://drive.google.com/file/d/1jZzrKsU5J4RLEgtrM_aytycyWBEdGNs8/view) | `low_udp.csv` |
| High-rate TCP | [Drive](https://drive.google.com/file/d/1Cc9SZEwfFQzmbg9LWS2hh9FUQk78Rm1s/view) | `high_tcp.csv` |
| Low-rate TCP | [Drive](https://drive.google.com/file/d/1EAKDysdYaG6nOWZgskoO0O6NubjwtURx/view) | `low_tcp.csv` |

Place files in `data/raw/hld_ddosdn/`. The config filenames are local conventions, not verified original archive member names. Confirm each file's provenance, scenario, label semantics, and normal traffic before running. Align feature headers across the three files at each rate. `__last__` selects the documented last class column; replace it with the verified column name once obtained. If only attack traffic is provided, obtain matching benign captures before using these configs.

Searches of GitHub, Kaggle, Hugging Face, Zenodo, and web results did not identify a verified publicly downloadable HLD CSV mirror. The public HLD analysis repository found during discovery contains notebooks and links back to the restricted source, rather than raw data. A search result called “HLD-DDoSDN dataset samples distribution” is a paper table, not a substitute for flow-level training data.

## Available fallback: LR-HR DDoS 2024

Primary sources: [author's repository](https://github.com/Abdussalaam/LR-HR-DDoS-2024-Dataset-for-SDN-Based-Networks) and [Kaggle dataset](https://www.kaggle.com/datasets/abdussalamahmed/lr-hr-ddos-2024-dataset-for-sdn-based-networks).

```bash
python scripts/download_data.py lr_hr_2024
```

Public download verified without authentication. The downloaded archive contains one CSV with 113,407 rows and 25 columns, including `Label`: 42,899 normal (0), 70,508 malicious (1). The Kaggle metadata describes both high-rate and low-rate SDN traffic, and identifies GNU Free Documentation License 1.3. Its narrative sample counts differ from the actual file; report the observed counts and saved checksum.

**The CSV has no separate attack-rate, scenario, or attack-type label.** Therefore `configs/lr_hr_2024.json` evaluates pooled binary detection only. Numeric `protocol` is excluded by default, as are port identifiers. Do not use `protocol` to infer attack rates or assume it provides validated TCP-SYN/UDP/ICMP attack categories.

This is a practical dataset for continuing model development, but it is not HLD-DDoSDN and cannot satisfy the requested rate-by-rate comparison without additional metadata. A substitution requires agreement with the teacher; the required HLD configs remain available independently.

Suggested discussion with the teacher: the six official HLD files require access; either provide accessible HLD files or approve a replacement with explicit high/low-rate scenario annotations. LR-HR's public binary file alone supports only a pooled comparison.
