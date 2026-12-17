> Copy of `COMP333_Stage2_Naaf/prompts/stage2_llm_record.md` (Naaf, Stage 2), placed here so all prompts sit under `prompts/` by stage and LLM. The original stays in `COMP333_Stage2_Naaf/` because the Stage 2 scripts and notebooks use that folder.

# Stage 2 — LLM interaction and validation record

## Actual instruction received in this chat
> do it

Context supplied by the user immediately before that instruction: the user's teammate requested a data cleaning/preparation pipeline, while Naj handles the training/test split, model, baseline, evaluation metric, and cross-validation folds; the shared uploaded project ZIP is `comp333project-main.zip`.

## Assistance provided
- Proposed source-data audits for missingness, negative counts, duplicate facility/timestamp pairs, and IQR outliers.
- Implemented an explicit 23:00-to-next-day-08:00 label alignment using facility/time keys.
- Recommended retaining occupancy above 100%, never imputing labels, and excluding uncertain historical publication-timestamp features.
- Suggested training-only imputation/scaling/encoding and chronological splits.
- Added five reproducible ablation model settings and comparison of F1 on identical splits.

## Verification against source data
- Parsed `data/integrated_er.csv` and checked row counts, date coverage, null patterns, duplicate keys, IQR fences and target availability.
- Confirmed 28,056 source rows, 21 facilities, 5,383 missing occupancy readings, 110 IQR flags, and 934 observed 23:00/08:00 prediction pairs.
- Confirmed output invariants in `prepare_stage2.py`, including no duplicate facility/date input pairs and exactly +9 hours between input and target.
- Confirmed the model comparison uses train-fitted transformation objects with validation/test only transformed, and selected the test model based on validation F1.

## Human judgment / accepted and rejected suggestions
- Accepted IQR detection as a *review flag*, rejected automatic removal of all outliers because unusually high occupancy may be genuine.
- Accepted median imputation of predictors only, rejected imputation of the outcome label.
- Accepted lagged weather, rejected using same-day daily-summary weather at 23:00 because point-in-time availability is unverified.
- Deferred using cumulative fiscal-period features because the archive does not establish when those figures became available.
- Added a one-date gap between chronological split periods as a conservative protection.
- Do not claim the F1 gain came from cleaning alone: feature engineering, especially hospital encoding, also changed.

## Measured effect
See `COMP333_Stage2_Naaf/outputs/validation_comparison.csv` and `COMP333_Stage2_Naaf/outputs/test_once.json` for measured F1 and accuracy. These metrics are preliminary on the uploaded archive and should be rechecked by the team after any data refresh.

**Authenticity note:** This file records this chat interaction, not a fabricated sequence of detailed historical prompts. Team members should append their actual prompts and validation actions for their own sections.
