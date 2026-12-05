# Modeling — Claude

## Project context
Predict whether a Montréal hospital’s ER stretcher occupancy will exceed 100% at 08:00 the next day, using 23:00 features from `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`. Required models: persistence baseline + logistic regression. Primary metric: Macro-F1. Use the chronological `split` column (train / validation / test).

## Prompt
Ask for a modeling plan on `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv` with these constraints:
- Models: (1) persistence baseline, (2) logistic regression
- Metric: Macro-F1
- Use existing train / validation / test splits; select on validation only; score test once
- Train-only impute / scale / encode; no leakage from next-morning occupancy

Requested plan sections: persistence rule, logistic features + preprocessing, selection protocol, metrics to log, implementation checklist, risks.

## Claude response (summary)

### Persistence baseline
`pred = 1 if occupancy_23 > 100 else 0` (strict `>` to match the label). Fits nothing. Claude computed approx. validation Macro-F1 ≈ 0.853 — logistic must beat this clearly.

### Logistic regression
- Drop: `occupancy_next_08`, timestamps, `facility_name`, `weekday`, and `month` (val/test are October-only).
- Candidate feature sets:
  - F1: `occupancy_23`, `waiting_23`, `present_23`
  - F2: F1 + `day_sin`, `day_cos` + prior-day weather
  - F3: F2 + one-hot `facility_id`
- Preprocess (train-only): numeric median impute (+ missing indicators) → StandardScaler; `facility_id` OneHotEncoder(`handle_unknown="ignore"`).
- Small grid: `C ∈ {0.01, 0.1, 1, 10}`, `class_weight ∈ {None, "balanced"}`, threshold fixed at 0.5.

### Protocol
1. Exclude `embargo` rows (34 gap days between splits).
2. Fit on train; select highest validation Macro-F1 (tie → simpler features, then smaller `C`).
3. Keep train-only fit for the final model (so val describes the tested model).
4. Score test once for persistence + selected logistic; do not retune after test.

### Metrics / caveats
Log Macro-F1 (required), per-class F1/precision/recall, confusion matrix, accuracy. Caveats: ~72% positive class; short archive; facility identity may dominate; Stage 2 already peeked at test once via `test_once.json`.

## Human judgment
Accepted Claude’s persistence rule, Macro-F1 selection (vs handoff’s positive-class F1), embargo exclusion, fixed 0.5 threshold, and dropping `month`. Locked this as the **team protocol on validation generalization rules** (fixed threshold, no month, train-only fit) — not by comparing test scores after the fact. Test is confirmation only.

Facility caveat: the grid jump is mostly `facility_id` (F1/F2 val Macro-F1 ~0.89 → F3 ~0.95). The model partly learns hospital base rates already known from Phase 1; keep F3 for these facilities, but do not oversell the score as skill from nightly ER/weather features alone.

## Run results (`modeling/run_stage3_models.py`, Claude plan)
| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | 0.853 | 0.836 |
| Selected logistic (F3 + facility, C=10, class_weight=none, thr=0.5) | 0.945 | 0.923 |

Best val Macro-F1 by feature set: F1 ~0.893, F2 ~0.896, F3 ~0.945.

Artifacts: `modeling/outputs/claude_results.json`, `modeling/outputs/claude_validation_grid.csv`.
