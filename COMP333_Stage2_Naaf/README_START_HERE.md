# COMP 333 — Stage 2: Data Preparation
**Assigned pair:** Naaf (data cleaning and feature preparation), Naj (modeling and evaluation)

## First run
1. Open this folder in Jupyter / VS Code (Python with pandas, numpy, scikit-learn).
2. Run `python prepare_stage2.py` from this folder, or open `COMP333_Stage2_Naaf.ipynb` and run all cells.
3. Run `python model_handoff.py` to reproduce the reference comparison. **Naj should review and adapt this for the team's final modeling stage.**
4. Consult `outputs/data_quality_summary.json`, `outputs/stage2_11pm_to_next8am.csv`, and the output comparison files.

The folder includes the original team's `data/integrated_er.csv` (28,056 records). The rest is generated from it. No external services or personal credentials are required.

## Preparation decisions
- Preserve measured occupancy above 100%; this is the project's outcome of interest, not a data-entry mistake.
- A zero occupancy measurement remains zero; a **missing** occupancy measurement does not become zero.
- Negative counts, if any, would be removed and reported. In this archive there were none.
- Flag IQR outliers for inspection, do not silently delete rare but possible events.
- Exclude records without a *measured next-morning label* from supervised training. Four hospitals have no measured occupancy at all.
- Use exactly 23:00 on input date and 08:00 the next day, matching on facility ID and timestamp. Data from 08:00 is used **only as the target**, never as an input.
- Avoid same-day full daily weather aggregates (not verified to be available by 23:00); use preceding-day values instead.
- Exclude fiscal-period cumulative fields because their publication/availability timestamps cannot be confirmed for historical 23:00 predictions.
- Encode hospital ID as a category; do not use it as a numeric magnitude.
- Keep numerical missing predictor values missing until train-only preprocessing; no median, scaling parameter, or category vocabulary is fit on validation/test data.
- Reserve a gap/embargo date between chronological train/validation/test partitions.

## What is actually tested
- 934 complete future-label pairs; 560 train, 170 validation, 170 test, 34 skipped in date gaps.
- Compare 5 step-wise model variants on the **same row universe and chronological split**.
- Selection uses the validation F1 for the overcrowded class; one held-out test evaluation of the selected variant.
- This is *not* yet full rolling-origin cross-validation; the team should add time-aware CV and verify newer data before final claims.
- The results are constrained by the short 2026-09-02 through 2026-10-28 archive and severe class/hospital availability differences.
- A comparison with the original non-augmented raw data cannot completely avoid the minimal preprocessing a classifier needs (e.g. numeric imputation); the A variant is therefore a **minimal runnable baseline**, not unprocessed NaNs fed directly to a classifier.

## Hand off to Naj
Share `outputs/stage2_11pm_to_next8am.csv`, `model_handoff.py`, and `outputs/validation_comparison.csv`. Naj can use existing splits and compare the same features, train a persistence baseline, add rolling-origin CV on training data, and prepare model/testing demonstrations. Please do not select a model on the held-out test score. Refresh the source archive if newer snapshots exist.

## Suggested 2-slide summary
**Data quality:** 5,383 missing occupancy values in 28,056 total records (19.19%); 110 IQR high/low flags, none automatically deleted; 16,219 occupancy readings above 100% preserved; four completely missing-label hospitals.

**Preparation effect:** Sequential validation results and held-out test from `outputs/validation_comparison.csv` and `outputs/test_once.json`. Report F1 *deltas* from the baseline, including steps with zero effect. Do not present the feature-addition benefit as if it resulted solely from imputation/scaling.

## Reporting LLM use
The professor's final-project instructions require documenting LLM prompts, suggestions, verification, and human changes. The actual user prompt and verified decisions are logged in `prompts/stage2_llm_record.md`. Add any further verbatim prompts from the team as you work; do not invent past prompts.
