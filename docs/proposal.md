# Group 6 — Machine Learning-Based DDoS Detection in SDN

## Motivation

Distributed Denial-of-Service attacks can overload the controller of a Software-Defined Network and disrupt network services. Machine learning can help distinguish malicious from legitimate traffic, but detection quality, false alarms, and computational cost remain important considerations. Low-rate attacks are less visible than high-rate flooding, so a model ranking based only on prominent attacks may not hold under subtler conditions.

## Scope

Compare Logistic Regression, Decision Tree, Random Forest, and XGBoost on the publicly available DDoS Attack SDN dataset and the teacher-requested HLD-DDoSDN dataset. Within each experiment, all four classifiers use the same training/test partitions and preprocessing policy.

For HLD-DDoSDN, evaluate high-rate and low-rate TCP-SYN, UDP, and ICMP attack scenarios. Report pooled metrics per rate and per-protocol scenario metrics. These results depend on obtaining the actual scenario files and confirming their labels and normal-traffic coverage.

## Evaluation

Measure attack precision, recall, F1-score, false-positive rate, training time, and prediction time. Use reproducible seeds, record dataset versions/checksums, fit preprocessing only on training data, and inspect duplicate/capture leakage. Investigate detection-quality differences alongside timing rather than selecting a winner from accuracy alone.

## Deliverables

- Reproducible Python code and dataset configuration files.
- Dataset access/provenance notes and preprocessing documentation.
- Shared split assignments, per-model held-out predictions, and comparison tables.
- A report discussing high/low-rate behavior, false alarms, computational cost, and limitations.

## Dataset access status

The original SDN dataset is publicly downloadable. All six official HLD links currently require access. LR-HR DDoS 2024 is supported as an optional pooled binary experiment, but its public CSV lacks rate annotations. It is a separate dataset and does not replace the required HLD experiment. See [dataset notes](datasets.md) for sources.
