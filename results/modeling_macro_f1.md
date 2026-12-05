# Modeling Macro-F1 results

Source: `modeling/run_stage3_models.py` on `COMP333_Stage2_Naaf/outputs/stage2_11pm_to_next8am.csv`.

We chose Claude’s protocol because a fixed threshold and no `month` are less likely to overfit 170 validation rows; ChatGPT’s test score is reported for comparison only. Test is confirmation only.

| Model | Val Macro-F1 | Test Macro-F1 (confirmation) |
|---|---|---|
| Persistence (`occupancy_23 > 100`) | 0.853 | 0.836 |
| Logistic regression (F3 + facility_id, C=10, thr=0.5) | 0.945 | 0.923 |

**Caveat:** Most of the logistic lift vs F1/F2 (~0.89 val) comes from `facility_id` (hospital base rates), not calendar/weather. See `prompts/modeling/comparison.md`.

ChatGPT’s threshold-tuned validation score is omitted here (overfit on 170 rows); its confirmation test Macro-F1 was 0.862 under the rejected protocol. Ablations: keep `month` + thr=0.5 → test 0.916; drop `month` + tuned thr → test 0.907.

C grid includes 100; selected C remains 10. Test bootstrap 95% CI: persistence [0.769, 0.896]; Claude logistic [0.872, 0.963].
