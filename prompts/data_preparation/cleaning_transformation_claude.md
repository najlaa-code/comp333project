> Copy of `COMP333_Stage2_Naaf/prompts/stage2/claude_prompt_raw.md` and `COMP333_Stage2_Naaf/prompts/stage2/claude_response_raw.md` (Naaf, Stage 2), combined: prompt first, then response. The originals stay in `COMP333_Stage2_Naaf/` because the Stage 2 scripts and notebooks use that folder.

## Prompt

I'm working on a data science project predicting whether Montréal emergency rooms will exceed 100% stretcher occupancy at 8 AM the next day, using information available by 11 PM.

Our dataset has 28,056 records from 21 facilities, with 5,383 missing occupancy values. We retain genuine occupancy readings above 100%, exclude missing target labels, and use chronological training and test splits.

Recommend approaches for missing-value handling, outlier detection, feature transformation and preventing data leakage. Explain what you would validate before accepting each recommendation.


## Response

# Claude response — original text supplied by Naaf

A few framing points apply to all four areas.

- **Build the calendar grid first.** Create a complete facility × date grid before doing anything else. Compute lags and rolling features on that grid, then drop rows with a missing target only when fitting and scoring. If you drop them first, a "1-day lag" can silently become a 3-day lag.
- **Sanity-check the counts.** 28,056 / 21 is about 1,336 records per facility, roughly 3.7 years of daily data. The 5,383 missing values (about 19%) leave about 22,670 labeled rows. Confirm that your record structure matches this.

## 1. Missing values

**Recommendation**

- **Target:** Drop missing labels, as you planned, but treat the missingness as something to investigate, not just clean up.
- **Features:** Use a causal approach.
  - Carry the last observation forward with a staleness cap of 1–2 days.
  - Add a missing-indicator and a "days since last reading" feature.
  - Never interpolate or use centered windows, because both borrow from the future.
- **Baseline:** Compare against a gradient-boosting model (LightGBM or HistGradientBoosting) that handles NaN natively.
- **Imputer statistics:** Fit any facility-level medians on training data only.

**Validate before accepting**

- **Missingness mechanism.** Regress the missing flag on facility, day of week, month and prior-day occupancy. If hospitals are more likely to skip reporting when overloaded, the labeled data under-represents the very days you care about. In that case consider inverse-probability weighting or at least a sensitivity analysis.
- **Gap structure.** Check whether gaps are isolated days or long outages. A facility that stopped reporting for months is a different problem from random dropout.
- **Mask-and-recover test.** Hide known values in the validation period using the same gap pattern. Then measure imputation error and the change in downstream PR-AUC.
- **Staleness cap.** Check that performance doesn't degrade as the cap grows.

## 2. Outlier detection

**Recommendation**

- **Keep real surges.** Values above 100% are real signal, so keep them and never winsorize the target.
- **Flag, don't delete.**
  - Apply hard domain rules first: negative values, non-numeric entries, scale mix-ups (0–1 vs 0–100), exact duplicates and stuck values repeated for many days.
  - Then use facility-specific robust statistics (median/MAD or rolling quantiles) computed on training data. A global IQR will misfire because the 21 facilities differ in size.
- **Winsorize features only where needed.** Clip features at train-derived percentiles only for linear or neural models. Trees don't need it.

**Validate before accepting**

- **Capacity changes.** Occupancy is a ratio, so a change in stretcher capacity (the denominator) can create fake spikes. Check capacity over time and look for tiny-denominator facilities.
- **Surge coherence.** Real surges are autocorrelated and coincide across nearby facilities during flu or COVID waves. Isolated one-day spikes at a single site are more likely to be errors.
- **Manual review.** Have someone with domain knowledge review the top-flagged records.
- **Sensitivity.** Compare metrics with flagged points kept, removed and capped. If conclusions don't change, the choice is low-stakes.

## 3. Feature transformation

**Recommendation**

- **Target:** Define y as occupancy at 8 AM on D+1 above 100%, and decide explicitly whether exactly 100% counts.
- **Occupancy history:** Use lags (1, 2, 7 days), trailing rolling mean and max (3, 7, 14 days), days above 100% in the last 7, and distance from the threshold.
- **Calendar features:** Day of week, month or seasonal terms, Quebec holidays and facility ID.
- **External features:** Use weather forecasts as issued by 11 PM, not realized weather.
- **Skew and scaling:** Apply log1p or Yeo-Johnson to skewed count features for linear models, and scale only for linear or neural models.
- **Class imbalance:** Prefer class weights and PR-AUC/calibration over resampling.

**Validate before accepting**

- **Availability timestamp.** Every feature must have an "available at" time no later than 11 PM on D.
- **Drift.** Check train/test drift (PSI or KS) per feature.
- **Transform fit.** Confirm transformations were fit on training only.
- **Value over baselines.** Check that the features beat two simple baselines: persistence (today's occupancy above 100% predicts tomorrow's) and facility × day-of-week prevalence.
- **Class balance.** Check prevalence by facility and over time. Your test set needs enough positives for a stable estimate, so use block-bootstrap confidence intervals.

## 4. Leakage prevention

**Recommendation**

- **Splits.** Use a single global cutoff date for all facilities, with a gap of at least the horizon (and longer if any features look further ahead).
- **Tuning.** Use rolling-origin or expanding-window CV, never random k-fold. Touch the final test set once.
- **Pipeline.** Wrap all preprocessing (imputers, scalers, encoders, outlier thresholds) in a pipeline fit only on the training fold.
- **Target encoding.** If you use it for facility, do it out-of-fold in time order.
- **Revised data.** If occupancy values get revised after the fact, use as-of snapshots.
- **Cross-facility features.** Use only data timestamped before 11 PM.
- **Duplicates.** Deduplicate before splitting.

**Validate before accepting**

- **Timestamp audit.** Recompute a sample of features as of 11 PM from raw timestamped logs and compare them to the dataset.
- **Off-by-one check.** Confirm what the record date means (reading date or report date) and that the shift direction is right.
- **Random vs chronological split.** A large gap between the two suggests strong temporal dependence, and an implausibly high score suggests a leak.
- **Permutation test.** Shuffle the target within time blocks and confirm performance collapses.
- **Importance review.** Investigate any suspiciously dominant feature.
- **Persistence margin.** If the model barely beats persistence, or beats it implausibly, investigate.

One last note: report performance per facility and for the most recent months, not only in aggregate. A model can look good overall while failing at the few large sites where crowding matters most.
