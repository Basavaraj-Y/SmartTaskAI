# Dataset provenance and model evaluation

## Priority classification data

- **Source:** [javichur/jira-issue-dataset](https://github.com/javichur/jira-issue-dataset), file `100k-jira-issues-apache.csv`; its README describes more than 100,000 Apache-project Jira issues and cites the 2020 Jira Predictions project.
- **License:** The dataset repository includes an [Apache-2.0 license](https://raw.githubusercontent.com/javichur/jira-issue-dataset/main/LICENSE). Keep its attribution/license with any redistribution and confirm the institution accepts use of the issue text. The downloaded copy is kept locally under `deep_learning/datasets/raw/` and is not committed.
- **Inspected source fields:** the semicolon-delimited file has no header row. The first record and file layout identify these six fields: Issue Type, Issue Key, Resolution, Summary, Priority, and Status.
- **Used inputs/target:** Summary text and Issue Type are inputs; Priority is the target. Issue Key is used only to group train/validation/test splits by Jira project, never as a model input. Resolution and Status are excluded. In particular, final resolution/status fields are not model inputs.
- **Preprocessing:** malformed rows with fewer than six fields and rows missing the required type, summary, or priority are dropped. Any extra semicolon-separated fields in a summary are joined back together. Issue types are grouped into Bug, Improvement, New feature, and Other. Priority labels are mapped as Trivial/Low → Low; Minor/Normal → Medium; Major/High → High; Critical/Blocker/Urgent → Critical. The priority-label mapping is an explicit modelling choice, not a source-provided equivalence.
- **Sampling and split:** a seeded random sample of at most 20,000 valid records is used to keep local MPS/CPU training practical. Grouped splits hold out entire Jira projects from training and validation/test to reduce project-specific leakage; label distributions can therefore differ across splits. This run has 7 training, 1 validation, and 2 test projects, so validation and test project counts are small. The text vocabulary and TF-IDF baseline are fitted on training text only. Evaluation compares against majority-class and TF-IDF logistic-regression baselines.
- **Limitations:** Apache Jira issue summaries and project conventions are not representative of SmartTask AI users by default. Label mapping, source imbalance, and cross-project domain shift mean this model needs validation and preferably retraining on consented, representative task data before operational use.

The script records observed row counts, dropped rows, records used, split-level class counts, per-class metrics, raw and row-normalized confusion matrices, and baseline results in `deep_learning/experiments/evaluation.json`.

### Current measured holdout results

CPU run on 18 December 2026, seed 41. The priority model averages non-padding BiLSTM outputs and uses square-root inverse-frequency weights. Validation loss selects checkpoints. The same two test projects were examined in earlier experiments, so these results are exploratory. Reserve fresh projects for an independent assessment.

| Model | Held-out results | Baseline |
| --- | --- | --- |
| Priority, 4,040 issues | 60.50% accuracy, 24.21% macro-F1 | Majority 75.84% / 21.57%, TF-IDF logistic 68.71% / 26.17% |
| Completion, 900 synthetic tasks | MAE 1.72 days, RMSE 2.17 days | Median MAE 5.28 days |
| Delay, 1,350 synthetic snapshots | 97.78% accuracy, 97.24% macro-F1 | Majority 56.22% / 23.99% |

High accounts for 3,064 test issues and Low for only 36. The BiLSTM trails TF-IDF on both metrics. Its output needs human review. See evaluation.json for per-class results. Processed CSVs include split membership. The 6,000 duration and 9,000 delay examples are simulations. No historical SmartTask productivity data was available.

The simulated risk index is pending × complexity / (max(days left, 0) + 10) / 4 + 0.075 × overdue − 0.006 × progress percent. Below 0.12 means on-time, from 0.12 to below 0.55 means at-risk, and 0.55 or above means likely delayed. These labels measure a rule, not observed delivery outcomes. The generated task durations use the formula in completion_data with Gaussian noise and a 0.5–60 day clamp.

The priority confusion-matrix plots include both counts and row-normalized values. The completion scatter plot and delay confusion matrices are generated from held-out examples as well.

Classification score fields returned by the API are softmax outputs and are not probability-calibrated.

## Completion-time regression

No inspected public data file provides reliable task creation and resolution timestamps alongside the task-effort features required by this MVP. Training therefore uses generated synthetic examples only. Duration is generated from complexity, effort points, team size, and dependency count with bounded noise. These synthetic values are not real historical completion times. The random split is 70% training, 15% validation, and 15% test; model selection uses validation loss. The reported test MAE/RMSE are compared with a training-set median-duration baseline.

## Project-delay classification

The inspected Jira file contains no project deadline, project progress history, or project-level delivery outcome. Delay training therefore uses generated synthetic project snapshots. The On-time / At-risk / Likely delayed target is produced by a documented deterministic rule over generated progress, task counts, deadline distance, overdue-task count, and complexity. A random 70/15/15 train/validation/test split and a majority-class baseline are used. The result is a pipeline demonstration, not a validated delay predictor.

## Reproduce training and read results

```bash
python deep_learning/download_dataset.py
python deep_learning/train_models.py
```

If the raw priority file is not present, `train_models.py` explicitly records and uses a synthetic fallback for that model. It does not claim that fallback is public or historical data. Each model is trained and saved independently:

- `priority_bilstm.pt` and `priority_vocab.json`
- `completion_mlp.pt`
- `delay_ffn.pt`

Git includes all three checkpoints and the priority vocabulary. Use the commands above to recreate the excluded datasets and retrain. Holdout metrics and charts are emitted under `deep_learning/experiments/`. Scores in that report describe the recorded datasets and splits only and must not be presented as real-world accuracy.
