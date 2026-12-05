"""Prep-step Macro-F1 improvement table (fixed test set, logistic regression).

Trains the same model recipe four times on Stage 2 chronological splits,
changing only features / preprocessing. Scores Macro-F1 on the fixed test
split (threshold 0.5). Impute / scale / encode are fit on train only.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "COMP333_Stage2_Naaf" / "outputs" / "stage2_11pm_to_next8am.csv"
OUT_CSV = Path(__file__).resolve().parent / "improvement_table.csv"

LABEL = "overcrowded_next_08"
CORE = ["occupancy_23", "waiting_23", "present_23"]
TRANSFORM = [
    "occupancy_23",
    "waiting_23",
    "present_23",
    "day_sin",
    "day_cos",
    "temp_mean_prev_day",
    "precip_prev_day",
    "temp_max_prev_day",
]
# Fixed hyperparams across steps — only features/prep change.
CLF_KW = dict(max_iter=2000, random_state=42, C=1.0, class_weight=None)


def load_splits() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(
        CSV,
        dtype={"facility_id": str},
        parse_dates=["input_timestamp", "target_timestamp"],
    )
    train = df[df["split"] == "train"].copy()
    val = df[df["split"] == "validation"].copy()
    test = df[df["split"] == "test"].copy()
    assert len(test) == 170, f"expected 170 test rows, got {len(test)}"
    assert train["input_timestamp"].max() < val["input_timestamp"].min()
    assert val["input_timestamp"].max() < test["input_timestamp"].min()
    # Negatives already cleaned in Stage 2; assert for the Cleaning step story.
    for col in CORE:
        assert (train[col].dropna() >= 0).all()
        assert (test[col].dropna() >= 0).all()
    return train, val, test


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


def test_macro_f1(
    train: pd.DataFrame,
    test: pd.DataFrame,
    numeric_cols: list[str],
    cat_cols: list[str],
    *,
    add_indicator: bool,
    scale: bool,
) -> float:
    cols = numeric_cols + cat_cols
    pipe = build_pipeline(
        numeric_cols, cat_cols, add_indicator=add_indicator, scale=scale
    )
    pipe.fit(train[cols], train[LABEL])
    # Fixed threshold 0.5 (sklearn predict default).
    pred = pipe.predict(test[cols])
    return float(f1_score(test[LABEL], pred, average="macro", zero_division=0))


def main() -> None:
    train, _val, test = load_splits()

    # 1) Baseline — minimal usable inputs, median impute only.
    baseline = test_macro_f1(
        train, test, CORE, [], add_indicator=False, scale=False
    )
    # 2) Cleaning — same 3 + missing indicators (negatives already dropped).
    cleaning = test_macro_f1(
        train, test, CORE, [], add_indicator=True, scale=False
    )
    # 3) Transformation — + calendar/weather lags + scaling (keeps cleaning).
    transformation = test_macro_f1(
        train, test, TRANSFORM, [], add_indicator=True, scale=True
    )
    # 4) Feature selection — Claude F3: + facility_id one-hot; drop month.
    feature_selection = test_macro_f1(
        train,
        test,
        TRANSFORM,
        ["facility_id"],
        add_indicator=True,
        scale=True,
    )

    scores = {
        "Baseline": baseline,
        "Cleaning": cleaning,
        "Transformation": transformation,
        "Feature selection": feature_selection,
    }

    print("Fixed test set n =", len(test))
    print("Test Macro-F1 by prep step (threshold 0.5):")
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
    print()
    print(table.to_string(index=False))
    print()
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
