# Modeling — ChatGPT

## Project context
Same Stage 3 modeling task as Claude: next-day 08:00 overcrowding from `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`, with persistence + logistic regression, Macro-F1, and the existing chronological splits.

## Prompt
Identical modeling-plan request as in `claude.md`: persistence + logistic regression, Macro-F1, train/val/test as in `split`, validation-only selection, one test pass, train-only preprocessing, structured plan sections.

## ChatGPT response (summary)

### Persistence baseline
Predict `1` when `occupancy_23 > 100`, else `0`. If `occupancy_23` is missing, fall back to the training majority class.

### Logistic regression
- Features: `occupancy_23`, `waiting_23`, `present_23`, `day_sin`, `day_cos`, prior-day weather, categorical `facility_id`, and categorical `month`.
- Drop labels, timestamps, `split`, `facility_name`, and `weekday` (redundant with sin/cos).
- Preprocess (train-only): numeric median impute → StandardScaler; categorical most-frequent impute → OneHotEncoder(`handle_unknown="ignore"`).
- Grid: `C ∈ {0.01, 0.1, 1, 10}`, `class_weight ∈ {None, "balanced"}`, optional decision thresholds `0.30–0.70` step `0.05`.

### Protocol
Fit all transforms and models on train only. Select max validation Macro-F1 with ties broken by threshold `0.50`, then smaller `C`, then no class weighting. Freeze pipeline + threshold; evaluate persistence and logistic on test once; do not revise after test.

### Metrics / caveats
Required Macro-F1 on val and test; also per-class metrics, confusion matrix, balanced accuracy, PR/ROC-AUC. Risks: imbalance, unstable threshold tuning on 170 val rows, short time span, facility memorization, correlated occupancy/waiting/present counts.

## Human judgment
Ran ChatGPT’s plan as specified (including `month` and the threshold grid) for documentation, but did **not** adopt it as the team protocol. Threshold tuning on 170 validation rows was always risky; the tuned validation Macro-F1 (~0.960) is an overfit artifact and must **not** be presented as a real win in results tables or slides. Team protocol stays Claude’s fixed 0.5 / no-month rules, locked without using test to choose.

## Run results (`modeling/run_stage3_models.py`, ChatGPT plan)
| Model | Role | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence | Shared baseline | 0.836 |
| ChatGPT logistic (facility+month, C=1, thr=0.35) | Rejected protocol (threshold overfit) | 0.862 |

Do not cite the tuned validation Macro-F1 (~0.960) as a competing score. The useful finding is that the threshold grid looked strong on val and failed to hold on test.

Artifacts: `modeling/outputs/chatgpt_results.json`, `modeling/outputs/chatgpt_validation_grid.csv`.
