# Direct LLM prediction — ChatGPT

## LLM
- **Name / version:** GPT-5.6 via Cursor (`gpt-5.6-sol-high`), 2026-12-05
- **Protocol:** fresh Cursor chat; allowed files only = labeled train+val WITH target, and test features WITHOUT target. Scoring labels were not provided to the chat.
- **Note:** Handout prefers Claude/ChatGPT apps outside the repo for verification purity; this Cursor stand-in still follows the “dataset with target column” protocol. External-app redo remains available for Nicole/Alex (Testing).

## Prompt (verbatim)

```text
You are ChatGPT doing COMP 333 direct LLM prediction. Do NOT open any file except the two CSVs named below. Do NOT open `_score_labels_only.csv`, modeling outputs, or prior prediction files.

## Allowed files only
1. results/direct_llm/train_val_with_target.csv — labeled train+validation rows WITH target overcrowded_next_08
2. results/direct_llm/test_features_only.csv — 170 test rows WITHOUT the target

## Task
1. Analyze the labeled dataset (patterns by facility, occupancy_23, waiting_23, etc.).
2. Predict overcrowded_next_08 ∈ {0,1} for EVERY row in the test features file.
3. Write results/direct_llm/chatgpt_preds.csv with header:
facility_id,input_timestamp,prediction
and 170 data rows matching test keys.
4. Also write prompts/direct_llm/chatgpt_response_raw.md with analysis summary, decision rule, and 170/170 coverage confirmation.

Label definition: 1 iff next-day 08:00 stretcher occupancy % > 100.
```

## ChatGPT response (full)

See also `chatgpt_response_raw.md` (written by the model during the run). Summary of the returned analysis:

Labeled set: 730 rows, 17 facilities, 72.5% positive. Facility priors are strong (several hospitals always positive in-sample; Heart Institute always negative). `occupancy_23` is the main continuous signal within facility; waiting/present mostly track occupancy; day/weather not reliable overrides.

**Decision rule:** facility priors for always-positive / always-negative sites; otherwise facility-specific `occupancy_23` cutoffs (Verdun 77, Sainte-Justine 175, Children's 92, etc.).

Coverage: **170/170** rows in `results/direct_llm/chatgpt_preds.csv` (126 ones / 44 zeros).

## Human judgment / scoring
Scored after the fact on Stage 2 test labels. Direct ChatGPT test Macro-F1 = **0.932** (same predictions as Direct Claude; persistence 0.836; trained logistic 0.923). Slightly higher point estimate than the trained model, but **net 1-row** difference on test — in practice **tied**. Differs from persistence on **17/170** rows.
