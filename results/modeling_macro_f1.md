# Modeling Macro-F1 results

Source: `modeling/run_stage3_models.py` on `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`.

Team protocol locked on validation generalization rules (Claude: fixed threshold 0.5, no `month`). Test is confirmation only.

| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence (`occupancy_23 > 100`) | 0.853 | 0.836 |
| Logistic regression (F3 + facility_id, C=10, thr=0.5) | 0.945 | 0.923 |

**Caveat:** Most of the logistic lift vs F1/F2 (~0.89 val) comes from `facility_id` (hospital base rates), not calendar/weather. See `prompts/modeling/comparison.md`.

ChatGPT’s threshold-tuned validation score is omitted here (overfit on 170 rows); its confirmation test Macro-F1 was 0.862 under the rejected protocol.
