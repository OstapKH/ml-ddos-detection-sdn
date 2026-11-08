# Experimental protocol

## Question and scope

How do four classical classifiers compare in detection quality, false alarms, and computational cost on SDN traffic? Does their ranking persist on less visible low-rate attacks? The required datasets are the DDoS SDN dataset and HLD-DDoSDN. LR-HR DDoS 2024 is an optional fallback pending agreement on the project's dataset scope.

## Baseline procedure

1. Load CSVs, trim header whitespace, reject unknown labels, and normalize the target to benign=0 / attack=1. Inputs must contain both classes. HLD's default mapping is specifically for binary exports; multiclass labels require a different explicit mapping.
2. Exclude the target, export row indices, and configured identifiers before modeling. The original dataset drops timestamps, switch/port identifiers, and IPs. HLD templates drop flow IDs, IPs, ports, timestamps, and Protocol. Review actual headers when data become available. Metadata about rate, source file, and scenario is never appended to model inputs.
3. Remove identical feature vectors globally within each experiment before splitting. Reject conflicting labels for identical feature vectors. Record removed row counts. This changes the sample distribution and must be reported. Compare with a capture/group split in the final study when capture identifiers are available.
4. Make one 80/20 split with seed 42, stratified by normalized class and source protocol scenario. Reuse it for all four models. Each protocol/class must occur in both partitions.
5. Fit median numeric imputation, numeric standardization, categorical mode imputation, and one-hot encoding using training rows only. Unknown test categories are ignored. Infinite numeric values become missing. All models use the same preprocessing policy; each fits its own pipeline on the same training rows.
6. Fit each fixed baseline once. Use default decision thresholds and no test-set selection, resampling, or class reweighting. Logistic Regression has a maximum of 2,000 iterations; Decision Tree uses library defaults; Random Forest uses 200 trees; XGBoost uses 200 estimators, depth 6, learning rate 0.1, and histogram tree construction. The full settings and dependency versions are saved.
7. Compute held-out metrics. Save every model's predictions, source row positions, and common split. Per-protocol HLD scores use the source scenario, not a protocol value inferred from features.

## Metrics

Attacks are the positive class. TP means an attack detected; FP means benign traffic flagged as an attack. Report:

| Metric | Definition |
| --- | --- |
| Precision | TP / (TP + FP) |
| Recall | TP / (TP + FN) |
| F1-score | 2 × precision × recall / (precision + recall) |
| False-positive rate | FP / (FP + TN) |
| Training time | Wall-clock time for preprocessing fit/transform and classifier fit |
| Prediction time | Median wall-clock time for preprocessing and prediction on the full test batch |

Undefined precision, recall, and F1 use zero, with confusion counts saved for interpretation. FPR is blank/null when no benign examples exist. Reports use proportions, not percentages. Prediction timing follows one warm-up and five measured repetitions by default. Save all repeats and microseconds per test row. This is batch throughput; it is not single-packet latency or controller latency. Per-protocol rows omit timing because timing measures the pooled test batch.

Models run sequentially with estimator and numerical library threads limited to one. Record the host platform and avoid competing workloads. Model size, memory cost, controller overhead, and repeated training-time variation are outside this base's measured scope.

## Limits and next steps

- Random row splits can retain related flows from the same capture on both sides even after exact duplicate removal. Use capture/session grouping or a temporal holdout when metadata permit; avoid presenting this baseline as performance on unseen networks.
- Deduplicating pooled HLD files can remove rows shared between scenarios. Check source/class counts before drawing per-protocol conclusions; retained metadata belongs to the first occurrence.
- Separate HLD high/low experiments compare models within each rate; they do not test a detector trained only on high-rate attacks against low-rate traffic. Add that as a separate transfer experiment if desired.
- Raw feature schemas differ between datasets. Compare models within a dataset; raw training times across datasets reflect both size and feature differences.
- Inspect suspiciously perfect scores, source-specific features, and Logistic Regression convergence warnings before using results in the report.
- Final evaluation should predeclare repeated seeds or grouped folds, provide uncertainty estimates, and keep any hyperparameter search within training folds. Do not tune on the held-out test set.
- Never label LR-HR fallback metrics as HLD metrics or invent rate labels from arbitrary packet-rate thresholds.
