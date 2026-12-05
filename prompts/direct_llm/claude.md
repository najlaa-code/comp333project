# Direct LLM prediction — Claude (Cursor)

## Project context
Predict `overcrowded_next_08` ∈ {0,1} on the fixed Stage 2 test split (170 rows) using only 23:00 features. No training, no label leakage. Label means next-day 08:00 stretcher occupancy % > 100.

## Prompt
Using only these columns from `results/direct_llm/test_features_only.csv`:

`facility_id`, `facility_name`, `occupancy_23`, `waiting_23`, `present_23`, `day_sin`, `day_cos`, `temp_mean_prev_day`, `precip_prev_day`, `temp_max_prev_day`, `input_timestamp`

For every row, binary-predict `overcrowded_next_08`. Return CSV:

```text
facility_id,input_timestamp,prediction
```

Cover all 170 rows. Batch if needed; do not drop rows.

## Claude response (decision criteria)
Applied row-by-row judgment with an explicit policy (not a fitted model):

1. **Persistence:** occupancy_23 ≥ 140 strongly favors 1; ≥ 115 favors 1; ≥ 100 weakly favors 1; ≤ 85 favors 0.
2. **Backlog:** waiting_23 ≥ 25–40 and high `present_23` push toward 1.
3. **Facility type (domain prior, not fitted on this test set):** Douglas / IUSMM / Institut de cardiologie lean 0 unless clearly extreme; pediatric ERs (Sainte-Justine, Montréal Children’s) need stronger backlog to call overcrowded.
4. **Weather:** cold / precip only tiny nudges.

Predictions: `results/direct_llm/claude_preds.csv` (170 rows; 127 predicted positive).

## Batching / coverage
All 170 rows scored in one pass. No truncation; keys match `test_features_only.csv` exactly.

## Notes
Claude predictions were produced in this Cursor session. Labels in `test_for_llm.csv` were used only later for Macro-F1 scoring, not during judgment.
