# Direct LLM prediction — Claude

## LLM
- **Name / version:** Claude Opus 5.5 via Cursor (`claude-opus-5-5-high`), 2026-12-05
- **Protocol:** fresh Cursor chat; allowed files only = labeled train+val WITH target, and test features WITHOUT target. Scoring labels (`_score_labels_only.csv`) were not provided to the chat.

## Prompt (verbatim)

```text
You are Claude doing COMP 333 direct LLM prediction. Do NOT open any file except the two CSVs named below. Do NOT open `_score_labels_only.csv`, modeling outputs, or prior prediction files.

## Allowed files only
1. results/direct_llm/train_val_with_target.csv — labeled train+validation rows WITH target overcrowded_next_08
2. results/direct_llm/test_features_only.csv — 170 test rows WITHOUT the target

## Task
1. Analyze the labeled dataset (patterns by facility, occupancy_23, waiting_23, etc.).
2. Predict overcrowded_next_08 ∈ {0,1} for EVERY row in the test features file.
3. Write results/direct_llm/claude_preds.csv with header:
facility_id,input_timestamp,prediction
and 170 data rows matching test keys.
4. Also write prompts/direct_llm/claude_response_raw.md with analysis summary, decision rule, and 170/170 coverage confirmation.

Label definition: 1 iff next-day 08:00 stretcher occupancy % > 100.
```

## Claude response (full)

See also `claude_response_raw.md` (written by the model during the run). Summary of the returned analysis:

The labeled set (730 rows) has a 72.5% positive rate. `occupancy_23` dominates; facility identity changes the occupancy→morning mapping strongly (always-overcrowded adult sites vs Sainte-Justine rarely overcrowded even at high overnight occupancy). Waiting/present/weather/day-of-week added little once facility + occupancy were used.

**Decision rule:** predict 1 iff `occupancy_23 > T[facility]` with per-facility thresholds fit on labeled data (always-1 for several adult hospitals; Sainte-Justine T≈170; community hospitals ~73–93; specialty sites ~100).

Coverage: **170/170** rows in `results/direct_llm/claude_preds.csv` (126 ones / 44 zeros).

## Human judgment / scoring
Scored on the held-out Stage 2 test labels only after predictions were written. Direct Claude test Macro-F1 = **0.932** (persistence 0.836; trained logistic 0.923). Slightly higher than the trained model, but only a **net 1-row** difference on test (disagree on 5/170) — in practice **tied**. Differs from flat persistence on **17/170** rows — facility-specific thresholds are the lift vs persistence.
