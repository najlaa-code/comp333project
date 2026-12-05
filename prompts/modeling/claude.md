# Modeling — Claude

## LLM
- **Name / version:** Claude Opus 5.5 via Cursor (`claude-opus-5-5-high`), 2026-12-04
- **Role:** Stage 3 modeling-plan consultation (advice only; no training in the chat)

## Project context
Predict whether a Montréal hospital’s ER stretcher occupancy will exceed 100% at 08:00 the next day, using 23:00 features from `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`. Required models: persistence baseline + logistic regression. Primary metric: Macro-F1. Use the chronological `split` column (train / validation / test).

## Prompt (verbatim)

```text
You are Claude, consulted for COMP 333 Stage 3 modeling (Montreal ER overcrowding prediction). Do NOT write or edit project files. Do NOT run training. Return only a modeling PLAN as advice.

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

## Claude response (full)

# Stage 3 modeling plan for `stage2_11pm_to_next8am.csv`

I didn't edit any files or run training. I only read the CSV and the handoff outputs, and computed the persistence rule's scores with plain Python.

**Before you start, there are three things the brief doesn't mention:**
- **There's a fourth split.** Besides train/validation/test, the `split` column has an `embargo` value on 34 rows: Oct 5 and Oct 16, 17 facilities each. These are buffer days between the other splits. That's how you get 560 + 170 + 170 + 34 = 934. Leave these rows out of fitting and scoring.
  - Train: Sep 2 – Oct 4
  - Validation: Oct 6 – 15
  - Test: Oct 17 – 26
- **The test set has already been scored once.** `model_handoff.py` evaluated test and saved the result to `test_once.json` (variant E, test Macro-F1 0.907). Stage 3 test numbers should be described as a second look at test, and nothing should be tuned after seeing them.
- **The handoff selected on the wrong metric.** It picked its variant by validation positive-class F1, not Macro-F1. Variant E also wins on Macro-F1 (0.952 on validation), so the choice holds, but Stage 3 should re-select explicitly on Macro-F1.

---

## 1. Persistence baseline

The rule: predict overcrowded at 08:00 tomorrow if occupancy at 23:00 tonight is already over 100%.

```
pred = 1 if occupancy_23 > 100 else 0
```

- Use a strict `>` so it matches how the label is defined.
- It fits nothing, so it has no train-time dependency. It's the "tomorrow morning looks like tonight" baseline.
- `occupancy_23` has no missing values. If it ever does, fall back to that facility's most common label in train.
- Scores I computed (Macro-F1):

| Split | Macro-F1 |
|---|---|
| Train | 0.857 |
| Validation | 0.853 |
| Test | 0.836 (report only at the end) |

This baseline is strong. Logistic regression needs to beat 0.853 on validation clearly, not by a hair.

**Optional second baseline:** predict each facility's most common train label. This shows how much of logistic regression's gain comes just from knowing which hospital it is.

## 2. Logistic regression: features and preprocessing

**Columns to drop:**
- `occupancy_next_08`: this is the source of the label, so using it is leakage.
- `input_timestamp`, `target_timestamp`
- `facility_name`: duplicates `facility_id`.
- `weekday`: duplicates `day_sin`/`day_cos`, which encode day of week (Monday = 0).
- `month`: train covers September and October, but validation and test are October only. The model would treat it as a time-period stand-in that doesn't carry forward.

**Candidate feature sets (pick one on validation):**

| Set | Features |
|---|---|
| F1 core | `occupancy_23`, `waiting_23`, `present_23` |
| F2 | F1 + `day_sin`, `day_cos` + `temp_mean_prev_day`, `precip_prev_day`, `temp_max_prev_day` |
| F3 | F2 + `facility_id` (one-hot), the handoff's winner minus `month` |

**Preprocessing:** a single sklearn `Pipeline`/`ColumnTransformer`, fitted on train rows only.
- Numeric columns: `SimpleImputer(median, add_indicator=True)`, then `StandardScaler`.
  - Only the 17 weather values from the first day (Sep 2, in train) are missing.
- `facility_id`: read it as a string, then `OneHotEncoder(handle_unknown="ignore")`. All 17 facilities appear in every split.

**Hyperparameter grid** (small, because validation has only 170 rows):
- `C` ∈ {0.01, 0.1, 1, 10}
  - Keep L2 regularization. Five facilities are 100% positive in the data, which makes their one-hot columns perfectly separable without it.
- `class_weight` ∈ {None, "balanced"}
- Decision threshold fixed at 0.5. Tuning the threshold on the same 170 validation rows would inflate the validation score.

That's 3 feature sets × 4 values of C × 2 weightings = 24 configurations.

## 3. Training and selection protocol

1. Fit every configuration on `split == "train"` only.
2. Score each on `split == "validation"` using Macro-F1.
3. Pick the highest validation Macro-F1.
   - If two configurations are within about 0.01, prefer the simpler one: fewer features, then smaller `C`. Differences that small are noise on 170 rows.
4. Decide now whether the final model is refit on train + validation before the test run. I'd keep it train-only so the validation score describes exactly the model you test. Either way, write the choice down before touching test.
5. Score test once, for both the persistence baseline and the selected logistic model. Freeze the results file. No further changes after this.

## 4. Metrics to log

**Required:**
- Macro-F1 for persistence and for every logistic configuration on validation.
- Macro-F1 on test for the persistence baseline and the selected logistic model.

**Recommended:**
- Per-class precision, recall and F1. The minority class here is *not overcrowded* (about 25–28% of rows), so Macro-F1 depends mostly on getting those rows right.
- The confusion matrix.
- Accuracy and positive-class F1, so results can be compared with the handoff.
- ROC-AUC and PR-AUC as threshold-free checks.
- A bootstrap confidence interval resampled by whole days. Validation and test each cover only 10 days, so rows from the same day are correlated.
- Macro-F1 or accuracy broken down per facility.
- Logistic coefficients, to see whether facility identity dominates.

## 5. Implementation checklist

1. Load the CSV with `dtype={"facility_id": str}`. Assert the split date order: train before validation before test.
2. Drop the `embargo` rows and the columns listed in section 2.
3. Compute persistence on validation, and on test but don't look at it yet. Save it.
4. Build the pipeline and run the 24-configuration grid with train-only fits. Save a validation results table.
5. Select by validation Macro-F1 with the tie-break rule. Record the refit decision.
6. Run the single test evaluation. Write a new results file. Don't overwrite `test_once.json`.
7. Write up: the baseline vs. logistic table, per-class metrics, confusion matrix, day-level confidence intervals, per-facility results, and a note that test was already viewed during Stage 2.

## 6. Risks and caveats

- **Class imbalance:** about 72–75% of rows are positive. Always predicting 1 gives roughly 0.42 Macro-F1. Try `class_weight="balanced"`, but don't assume it helps.
- **Short time span:** the data covers about 8 weeks. Validation and test are 10 days each and October only. There's no seasonality (for example, winter flu), and the confidence intervals will be wide. A 0.02–0.03 gap between models is probably not meaningful.
- **Hospital heterogeneity:** facility positive rates run from 0% to 100%, and five facilities are always overcrowded. Much of the logistic model's skill may simply be "which hospital is it" rather than tonight's conditions. The per-facility breakdown and the facility-majority baseline make this visible. Don't claim the model generalizes to hospitals outside these 17.
- **Persistence is hard to beat.** If logistic regression doesn't clearly beat it on validation, report that honestly. It's a valid finding.
- **Weak extras:** weather and calendar features added essentially nothing in the handoff (variants C and D scored the same). Expect little from them.
- **Test already seen:** the Stage 2 test run means the final number isn't fully untouched. Keeping the grid small and fixed in advance limits how much this matters.

Now I'm getting the final answer ready.

## Human judgment
Accepted Claude’s persistence rule, Macro-F1 selection (vs handoff’s positive-class F1), embargo exclusion, fixed 0.5 threshold, and dropping `month`. We chose Claude’s protocol because a fixed threshold and no `month` are less likely to overfit 170 validation rows; ChatGPT’s test score is reported for comparison only. Test is confirmation only.

Facility caveat: the grid jump is mostly `facility_id` (F1/F2 val Macro-F1 ~0.89 → F3 ~0.95). The model partly learns hospital base rates already known from Phase 1; keep F3 for these facilities, but do not oversell the score as skill from nightly ER/weather features alone.

## Run results (`modeling/run_stage3_models.py`, Claude plan)
| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | 0.853 | 0.836 |
| Selected logistic (F3 + facility, C=10, class_weight=none, thr=0.5) | 0.945 | 0.923 |

C grid now includes 100; selected C remains 10 (edge not binding). Best val Macro-F1 by feature set: F1 ~0.893, F2 ~0.896, F3 ~0.945.

Artifacts: `modeling/outputs/claude_results.json`, `modeling/outputs/claude_validation_grid.csv`.
