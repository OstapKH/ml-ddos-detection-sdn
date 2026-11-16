# Datasets and provenance

Access checked on 2026-11-08. Raw data are not redistributed in this repository. Respect each source's terms and cite the dataset creators in the project report.

## DDoS Attack SDN

The supplied [reference repository](https://github.com/Kundan1976/ddos-detection-catboost) identifies [this Kaggle dataset](https://www.kaggle.com/datasets/aikenkazin/ddos-sdn-dataset). Its public download succeeds using a GET request (a HEAD request returned 404 during checking).

```bash
python scripts/download_data.py ddos_sdn
```

Expected CSV: `data/raw/ddos_sdn/dataset_sdn.csv`. Verified locally: 104,345 rows, 23 columns; target `label`, 0=benign and 1=attack. Headers include `pktcount`, `bytecount`, `dur`, `flows`, `Protocol`, and `pktrate`. The run manifest records the exact CSV checksum. This dataset's attack samples are not automatically assigned a high/low-rate label.

## DDoS-SDN-Tree-MultiClass

Primary source: [Mendeley Data Dataset](https://data.mendeley.com/datasets/8rngxmn7dz/1) (Alhamamy & Albermany, 2024).

This dataset focuses on advanced DDoS attack detection and categorization within Software-Defined Networking (SDN) landscapes, specifically tailored for Tree topology structures.

Unlike binary datasets, it incorporates a refined multiclass schema that distinguishes not only between normal and malicious traffic but also evaluates the intensity of DDoS attacks by classifying them as "weak" or "strong". The labeling convention is structured as follows:

0: Normal traffic

1: DDoS Attack Weak

2: DDoS Attack Strong

The data collection is aligned with the operational characteristics of the Mininet emulator, encompassing detailed network behavior descriptors such as packet rates, sizes, types, flow quantities, and protocol specifics, highlighting 35 pivotal network vulnerabilities. Place the downloaded files in data/raw/ddos_sdn_tree/ and verify feature headers, column mappings, and label semantics before running configurations.

> **Note on data acquisition:** Direct automated downloading via script (`urlopen`) from Mendeley Data is currently blocked by platform-level anti-bot protections and authentication redirects. Therefore, the dataset archive must be downloaded manually from the [official Mendeley Data page](https://data.mendeley.com/datasets/8rngxmn7dz/1) and placed locally into `data/raw/ddos_sdn_tree_multiclass/` prior to running preprocessing or training pipelines.

Expected CSV: `data/raw/ddos_sdn_tree_multiclass/DDoS_SDN_Tree_MultiClass.csv`.