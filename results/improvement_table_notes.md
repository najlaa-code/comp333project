# Improvement table notes

- **Metric:** Macro-F1 on the chronological Stage 2 test split (threshold 0.5).
- **Model config:** logistic regression `C=10`, `class_weight=None` — same as Stage 3 final (PR #2).
- **Delta column:** each `delta` is **New − Baseline** (cumulative vs the pre-prep baseline), matching the course table.
- **Baseline:** `data/integrated_er.csv` paired 23:00→next 08:00 with **no** Stage 2 cleaning; core features only; incomplete predictor rows dropped (no impute/scale/encode).
- **Cleaning:** Stage 2 negative-value drop + missing-value indicators on core features.
- **Transformation:** + `day_sin`/`day_cos`, prior-day weather, StandardScaler, and `facility_id` one-hot.
- **Feature selection:** chose `drop_month (9 features, Stage 3 final)` on validation Macro-F1 among core / +calendar+weather / +facility.
  - Selected features: ['occupancy_23', 'waiting_23', 'present_23', 'day_sin', 'day_cos', 'temp_mean_prev_day', 'precip_prev_day', 'temp_max_prev_day', 'facility_id']
  - Validation scores: {'all 10 (with month)': 0.936756, 'drop_month (9 features, Stage 3 final)': 0.945098, "4 features (Claude's pick)": 0.93151}
- Ownership: Naj owns the official improvement table / feature-selection writeup; this script is the reproducible starter.
