"""Prep-step Macro-F1 improvement table (fixed splits, logistic regression).

Baseline is trained on the collected integrated ER data *before* Stage 2 prep.
Later rows add cleaning, transformation, then validation-chosen feature selection.

Config locked to Stage 3 final model: C=10, threshold 0.5.
Impute / scale / encode fit on train only. Deltas are vs baseline (cumulative).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
INTEGRATED = ROOT / "data" / "integrated_er.csv"
STAGE2 = ROOT / "COMP333_Stage2_Naaf" / "outputs" / "stage2_11pm_to_next8am.csv"
OUT_CSV = Path(__file__).resolve().parent / "improvement_table.csv"
OUT_README = Path(__file__).resolve().parent / "improvement_table_notes.md"

LABEL = "overcrowded_next_08"
CORE = ["occupancy_23", "waiting_23", "present_23"]
CAL_WEATHER = ["day_sin", "day_cos", "temp_mean_prev_day", "precip_prev_day", "temp_max_prev_day"]
# Fixed to Stage 3 final protocol (PR #2).
CLF_KW = dict(max_iter=2000, random_state=42, C=10.0, class_weight=None)


def build_pairs_from_integrated(*, drop_negatives: bool) -> pd.DataFrame:
    """23:00 -> next 08:00 labels from collected data. Label construction only."""
    original = pd.read_csv(INTEGRATED, low_memory=False)
    original["timestamp"] = pd.to_datetime(original["ts_local"], errors="coerce")
    if original["timestamp"].isna().any():
        raise ValueError("unparseable timestamps in integrated_er.csv")
    original["facility_id"] = original["facility_id"].astype(str)
    original = original.sort_values(["facility_id", "timestamp"]).copy()

    measured = ["stretcher_occupancy_pct", "waiting", "present"]
    for column in measured:
        original[column] = pd.to_numeric(original[column], errors="coerce")

    if drop_negatives:
        negative_mask = original[measured].lt(0).any(axis=1)
        clean = original.loc[~negative_mask].copy()
    else:
        clean = original.copy()

    clean["snapshot_date"] = clean["timestamp"].dt.normalize()
    clean["hour"] = clean["timestamp"].dt.hour
    features = clean[clean["hour"] == 23].copy()
    features = features.rename(
        columns={
            "timestamp": "input_timestamp",
            "stretcher_occupancy_pct": "occupancy_23",
            "waiting": "waiting_23",
            "present": "present_23",
        }
    )
    features["target_timestamp"] = features["input_timestamp"] + pd.Timedelta(hours=9)
    labels = clean.loc[clean["hour"] == 8, ["facility_id", "timestamp", "stretcher_occupancy_pct"]].copy()
    labels = labels.rename(
        columns={"timestamp": "target_timestamp", "stretcher_occupancy_pct": "occupancy_next_08"}
    )
    paired = features.merge(labels, how="left", on=["facility_id", "target_timestamp"], validate="one_to_one")
    labelled = paired.loc[paired["occupancy_next_08"].notna()].copy()
    labelled[LABEL] = (labelled["occupancy_next_08"] > 100).astype("int8")
    labelled["input_date"] = labelled["input_timestamp"].dt.normalize()
    labelled["day_of_week"] = labelled["input_timestamp"].dt.day_of_week.astype(int)
    labelled["day_sin"] = np.sin(2 * np.pi * labelled["day_of_week"] / 7)
    labelled["day_cos"] = np.cos(2 * np.pi * labelled["day_of_week"] / 7)
    labelled["month"] = labelled["input_timestamp"].dt.month.astype(int)

    weather_columns = {
        "Mean Temp (°C)": "temp_mean_prev_day",
        "Total Precip (mm)": "precip_prev_day",
        "Max Temp (°C)": "temp_max_prev_day",
    }
    weather = clean[["snapshot_date", *weather_columns]].drop_duplicates("snapshot_date")
    weather = weather.rename(columns=weather_columns)
    labelled["previous_date"] = labelled["input_date"] - pd.Timedelta(days=1)
    labelled = labelled.merge(
        weather,
        how="left",
        left_on="previous_date",
        right_on="snapshot_date",
        validate="many_to_one",
    )
    return labelled


def attach_stage2_splits(pairs: pd.DataFrame) -> pd.DataFrame:
    """Reuse Stage 2 chronological split membership (same dates)."""
    stage2 = pd.read_csv(
        STAGE2,
        dtype={"facility_id": str},
        parse_dates=["input_timestamp"],
        usecols=["facility_id", "input_timestamp", "split"],
    )
    out = pairs.merge(stage2, on=["facility_id", "input_timestamp"], how="inner", validate="one_to_one")
    return out[out["split"].isin(["train", "validation", "test"])].copy()


def build_pipeline(
    numeric_cols: list[str],
    cat_cols: list[str],
    *,
    add_indicator: bool,
    scale: bool,
) -> Pipeline:
    num_steps: list[tuple] = [
        ("imputer", SimpleImputer(strategy="median", add_indicator=add_indicator))
    ]
    if scale:
        num_steps.append(("scaler", StandardScaler()))
    transformers = [("num", Pipeline(num_steps), numeric_cols)]
    if cat_cols:
        transformers.append(
            (
                "cat",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("onehot", OneHotEncoder(handle_unknown="ignore")),
                    ]
                ),
                cat_cols,
            )
        )
    pre = ColumnTransformer(transformers, remainder="drop")
    return Pipeline([("prep", pre), ("clf", LogisticRegression(**CLF_KW))])


def macro_f1(
    train: pd.DataFrame,
    eval_frame: pd.DataFrame,
    numeric_cols: list[str],
    cat_cols: list[str],
    *,
    add_indicator: bool,
    scale: bool,
) -> float:
    cols = numeric_cols + cat_cols
    # Drop rows the model cannot take when no imputation is used for baseline.
    if not add_indicator and not scale and not cat_cols:
        train_use = train.dropna(subset=numeric_cols).copy()
        eval_use = eval_frame.dropna(subset=numeric_cols).copy()
    else:
        train_use = train
        eval_use = eval_frame
    pipe = build_pipeline(
        numeric_cols, cat_cols, add_indicator=add_indicator, scale=scale
    )
    pipe.fit(train_use[cols], train_use[LABEL])
    pred = pipe.predict(eval_use[cols])
    return float(f1_score(eval_use[LABEL], pred, average="macro", zero_division=0))


def main() -> None:
    # Baseline pairs: collected data, no Stage 2 negative filter.
    raw_pairs = attach_stage2_splits(build_pairs_from_integrated(drop_negatives=False))
    # Cleaning pairs: Stage 2 cleaning (drop invalid negatives) + same splits.
    clean_pairs = attach_stage2_splits(build_pairs_from_integrated(drop_negatives=True))

    raw_train = raw_pairs[raw_pairs["split"] == "train"]
    raw_test = raw_pairs[raw_pairs["split"] == "test"]
    clean_train = clean_pairs[clean_pairs["split"] == "train"]
    clean_val = clean_pairs[clean_pairs["split"] == "validation"]
    clean_test = clean_pairs[clean_pairs["split"] == "test"]
    assert len(clean_test) == 170, f"expected 170 cleaned test rows, got {len(clean_test)}"

    # 1) Baseline — collected data, core features only, drop incomplete rows, no prep.
    baseline = macro_f1(
        raw_train, raw_test, CORE, [], add_indicator=False, scale=False
    )

    # 2) Cleaning — Stage 2 negative drop + missing-value indicators.
    cleaning = macro_f1(
        clean_train, clean_test, CORE, [], add_indicator=True, scale=False
    )

    # 3) Transformation: all 10 Stage 2 features (+ day_sin/day_cos/month, prior-day weather,
    #    StandardScaler, facility_id one-hot)
    transform_numeric = CORE + CAL_WEATHER + ["month"]
    transformation = macro_f1(clean_train, clean_test, transform_numeric, ["facility_id"],
                              add_indicator=True, scale=True)

    # 4) Feature selection: decided before looking at test (both LLMs, rolling-origin CV,
    #    Stage 3 ablation). month is October in all val/test rows and constant in every CV
    #    training window, so its gain can't be verified. At C=10 the 4- and 9-feature sets
    #    tie, so drop month only and keep the Stage 3 final 9 features.
    selected_name = "drop_month (9 features, Stage 3 final)"
    sel_nums, sel_cats = CORE + CAL_WEATHER, ["facility_id"]
    reference_sets = {
        "all 10 (with month)": (CORE + CAL_WEATHER + ["month"], ["facility_id"]),
        selected_name: (sel_nums, sel_cats),
        "4 features (Claude's pick)": (CORE, ["facility_id"]),
    }
    val_scores = {n: macro_f1(clean_train, clean_val, a, b, add_indicator=True, scale=True)
                  for n, (a, b) in reference_sets.items()}
    feature_selection = macro_f1(clean_train, clean_test, sel_nums, sel_cats,
                                 add_indicator=True, scale=True)

    scores = {
        "Baseline": baseline,
        "Cleaning": cleaning,
        "Transformation": transformation,
        "Feature selection": feature_selection,
    }

    print("Config: LogisticRegression C=10, threshold 0.5 (matches Stage 3 final).")
    print("Baseline source: data/integrated_er.csv (before Stage 2 prep).")
    print("Cleaned test n =", len(clean_test), "| raw baseline test n =", len(raw_test.dropna(subset=CORE)))
    print("Validation Macro-F1 by candidate feature set:")
    for name, score in val_scores.items():
        mark = " <-- selected" if name == selected_name else ""
        print(f"  {name:32s} {score:.6f}{mark}")
    print("Test Macro-F1 by prep step:")
    for step, score in scores.items():
        print(f"  {step:20s} {score:.6f}")

    rows = []
    for step, new_score in [
        ("Cleaning", cleaning),
        ("Transformation", transformation),
        ("Feature selection", feature_selection),
    ]:
        rows.append(
            {
                "step": step,
                "baseline_score": round(baseline, 6),
                "new_score": round(new_score, 6),
                "delta": round(new_score - baseline, 6),
            }
        )
    table = pd.DataFrame(rows)
    table.to_csv(OUT_CSV, index=False)

    selected_features = sel_nums + sel_cats
    notes = f"""# Improvement table notes

- **Metric:** Macro-F1 on the chronological Stage 2 test split (threshold 0.5).
- **Model config:** logistic regression `C=10`, `class_weight=None` — same as Stage 3 final (PR #2).
- **Delta column:** each `delta` is **New − Baseline** (cumulative vs the pre-prep baseline), matching the course table.
- **Baseline:** `data/integrated_er.csv` paired 23:00→next 08:00 with **no** Stage 2 cleaning; core features only; incomplete predictor rows dropped (no impute/scale/encode).
- **Cleaning:** Stage 2 negative-value drop + missing-value indicators on core features.
- **Transformation:** + `day_sin`/`day_cos`, prior-day weather, StandardScaler, and `facility_id` one-hot.
- **Feature selection:** chose `{selected_name}` on validation Macro-F1 among core / +calendar+weather / +facility.
  - Selected features: {selected_features}
  - Validation scores: { {k: round(v, 6) for k, v in val_scores.items()} }
- Ownership: Naj owns the official improvement table / feature-selection writeup; this script is the reproducible starter.
"""
    OUT_README.write_text(notes)

    print()
    print(table.to_string(index=False))
    print()
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_README.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
