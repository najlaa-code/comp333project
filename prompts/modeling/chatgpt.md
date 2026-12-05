# Modeling — ChatGPT

## LLM
- **Name / version:** GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-04
- **Role:** Stage 3 modeling-plan consultation (advice only; no training in the chat)

## Project context
Same Stage 3 modeling task as Claude: next-day 08:00 overcrowding from `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`, with persistence + logistic regression, Macro-F1, and the existing chronological splits.

## Prompt (verbatim)

```text
You are ChatGPT, consulted for COMP 333 Stage 3 modeling (Montreal ER overcrowding prediction). Do NOT write or edit project files. Do NOT run training. Return only a modeling PLAN as advice.

## Task
Propose a concrete modeling plan for:
`COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`

## Constraints (must follow)
- Models required: (1) persistence baseline, (2) logistic regression
- Primary metric: Macro-F1
- Use the existing chronological `split` column: train / validation / test — do not re-split
- Select model/config using validation Macro-F1 only; evaluate test ONCE after selection
- Avoid leakage: features are already lagged (23:00 inputs → next-day 08:00 label); keep train-only fit for impute/scale/encode

## CSV schema (header)
input_timestamp,target_timestamp,facility_name,occupancy_next_08,overcrowded_next_08,facility_id,occupancy_23,waiting_23,present_23,weekday,day_sin,day_cos,month,temp_mean_prev_day,precip_prev_day,temp_max_prev_day,split

## Label
`overcrowded_next_08` = 1 if next-day 08:00 stretcher occupancy > 100%, else 0

## Known prep context
~934 labeled rows; 560 train / 170 val / 170 test; facility_id categorical; prior-day weather; no cumulative ER fields.
Reference handoff already compared logistic variants A–E; facility encoding helped. Persistence baseline is still needed for the team's modeling stage.

## What to return (structured)
1. Persistence baseline definition (exact rule using available columns)
2. Logistic regression feature set + preprocessing
3. Training/selection protocol (val Macro-F1; when to touch test)
4. Metrics to log (Macro-F1 required; optional extras)
5. Short implementation checklist (steps a human would run)
6. Risks / caveats (class imbalance, short time span, hospital heterogeneity)

Keep the plan practical and specific to this CSV. Do not invent unavailable features.
```

## ChatGPT response (full)

## Modeling plan

### 1. Persistence baseline

Predict that the 23:00 overcrowding state persists until 08:00:

- Predict `1` when `occupancy_23 > 100`
- Otherwise predict `0`
- If `occupancy_23` is missing, use the training-set majority class as a fixed fallback

This matches the label’s strict `> 100%` definition.

### 2. Logistic regression

Features:

- Numeric:
  - `occupancy_23`
  - `waiting_23`
  - `present_23`
  - `day_sin`, `day_cos`
  - `temp_mean_prev_day`
  - `precip_prev_day`
  - `temp_max_prev_day`
- Categorical:
  - `facility_id`, treated as a string/category
  - `month`, treated as categorical

Exclude:

- Labels: `overcrowded_next_08`, `occupancy_next_08`
- Metadata: `input_timestamp`, `target_timestamp`, `split`
- `facility_name`, because it duplicates `facility_id`
- `weekday`, because `day_sin` and `day_cos` already encode weekday

Preprocessing pipeline:

- Numeric: training-set median imputation, then standardization
- Categorical: training-set most-frequent imputation, then one-hot encoding with unknown categories ignored
- Logistic regression with sufficient iterations for convergence

Candidate configurations:

- `C`: `0.01, 0.1, 1, 10`
- `class_weight`: `None`, `"balanced"`
- Optionally compare fixed probability thresholds such as `0.30–0.70` in `0.05` increments

Treat hyperparameters and threshold together as the configuration being selected.

### 3. Training and selection

1. Use the existing `split` values unchanged.
2. Fit every imputer, scaler, encoder, and logistic model using only `split == "train"`.
3. Evaluate candidate configurations on validation.
4. Select the configuration with the highest validation Macro-F1.
5. Use a deterministic tie-breaker:
   - Prefer threshold `0.50`
   - Then prefer smaller `C`
   - Then prefer no class weighting
6. Freeze the selected pipeline and threshold.
7. Do not refit preprocessing on validation data.
8. Only after selection, evaluate both the persistence baseline and selected logistic model on test in one final evaluation pass.
9. Do not use test results to revise the model.

### 4. Metrics to log

Required:

- Macro-F1 on validation and test

Also useful:

- F1 for each class
- Precision and recall for each class
- Confusion matrix
- Balanced accuracy
- Accuracy
- Positive-class prevalence and prediction rate
- PR-AUC and ROC-AUC for logistic probabilities

Only validation Macro-F1 should influence selection.

### 5. Implementation checklist

1. Load the CSV and validate split names and row counts.
2. Check missingness, class balance, and facility coverage by split.
3. Build persistence predictions from `occupancy_23 > 100`.
4. Build the train-only preprocessing and logistic pipeline.
5. Fit each logistic configuration on train.
6. Score each on validation Macro-F1.
7. Freeze the best configuration and decision threshold.
8. Evaluate persistence and logistic on test once.
9. Save a results summary containing configuration, split, Macro-F1, secondary metrics, and confusion matrices.

### 6. Risks and caveats

- Class imbalance can make accuracy misleading; Macro-F1 gives both classes equal importance.
- Threshold tuning on only 170 validation rows may be unstable. Keep the threshold grid small and predetermined.
- The short time span limits seasonal and weather conclusions.
- Facility one-hot encoding captures hospital heterogeneity but may partly memorize facility-specific prevalence.
- An unseen test facility will have no learned facility coefficient.
- Weather fields contain missing values, so train-only imputation is essential.
- `occupancy_23`, `waiting_23`, and `present_23` may be correlated; regularization should be retained.
- Results apply to known Montreal facilities and this observation period, not necessarily other hospitals or seasons.

## Human judgment
Ran ChatGPT’s plan as specified (including `month` and the threshold grid) for documentation, but did **not** adopt it as the team protocol. Threshold tuning on 170 validation rows was always risky; the tuned validation Macro-F1 (~0.960) is an overfit artifact and must **not** be presented as a real win in results tables or slides. Team protocol stays Claude’s fixed 0.5 / no-month rules because those rules are less likely to overfit 170 validation rows; ChatGPT’s test score is reported for comparison only.

Ablations (see `comparison.md`): fixing the threshold at 0.5 while keeping `month` raises confirmation test Macro-F1 from 0.862 → 0.916; dropping `month` while keeping threshold tuning raises it to 0.907. Both changes help; the original combined protocol overfits hardest.

## Run results (`modeling/run_stage3_models.py`, ChatGPT plan)
| Model | Role | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | Shared baseline | 0.836 |
| ChatGPT logistic (facility+month, C=1, thr=0.35) | Rejected protocol (threshold overfit) | 0.862 |

Do not cite the tuned validation Macro-F1 (~0.960) as a competing score.

Artifacts: `modeling/outputs/chatgpt_results.json`, `modeling/outputs/chatgpt_validation_grid.csv`, `modeling/outputs/chatgpt_ablations.json`.
