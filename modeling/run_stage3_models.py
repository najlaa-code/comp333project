"""Stage 3 modeling: persistence + logistic regression (Claude and ChatGPT plans).

Select on validation Macro-F1 only; score test once per plan.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "COMP333_Stage2_Naaf" / "outputs" / "stage2_11pm_to_next8am.csv"
OUT = ROOT / "modeling" / "outputs"
LABEL = "overcrowded_next_08"
C_GRID = [0.01, 0.1, 1.0, 10.0]
WEIGHTS = [None, "balanced"]


def load_frame() -> pd.DataFrame:
    df = pd.read_csv(CSV, dtype={"facility_id": str}, parse_dates=["input_timestamp", "target_timestamp"])
    # Chronological order: train < validation < test (embargo excluded from fit/score).
    usable = df[df["split"].isin(["train", "validation", "test"])].copy()
    train = usable[usable["split"] == "train"]
    val = usable[usable["split"] == "validation"]
    test = usable[usable["split"] == "test"]
    assert train["input_timestamp"].max() < val["input_timestamp"].min()
    assert val["input_timestamp"].max() < test["input_timestamp"].min()
    return usable


def metrics(y_true, y_pred) -> dict:
    return {
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "positive_f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
    }


def persistence_predict(frame: pd.DataFrame, train: pd.DataFrame) -> np.ndarray:
    fallback = int(train[LABEL].mode().iloc[0])
    occ = frame["occupancy_23"]
    pred = np.where(occ.isna(), fallback, (occ > 100).astype(int))
    return pred.astype(int)


def build_pipeline(numeric_cols: list[str], cat_cols: list[str], *, add_indicator: bool, C: float, class_weight):
    transformers = []
    if numeric_cols:
        num_steps = [("imputer", SimpleImputer(strategy="median", add_indicator=add_indicator))]
        num_steps.append(("scaler", StandardScaler()))
        transformers.append(("num", Pipeline(num_steps), numeric_cols))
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
    clf = LogisticRegression(max_iter=2000, random_state=42, C=C, class_weight=class_weight)
    return Pipeline([("prep", pre), ("clf", clf)])


def score_threshold(proba: np.ndarray, threshold: float) -> np.ndarray:
    return (proba >= threshold).astype(int)


def run_claude_plan(df: pd.DataFrame) -> dict:
    train = df[df["split"] == "train"]
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]

    feature_sets = {
        "F1_core": {
            "numeric": ["occupancy_23", "waiting_23", "present_23"],
            "categorical": [],
        },
        "F2_calendar_weather": {
            "numeric": [
                "occupancy_23",
                "waiting_23",
                "present_23",
                "day_sin",
                "day_cos",
                "temp_mean_prev_day",
                "precip_prev_day",
                "temp_max_prev_day",
            ],
            "categorical": [],
        },
        "F3_facility": {
            "numeric": [
                "occupancy_23",
                "waiting_23",
                "present_23",
                "day_sin",
                "day_cos",
                "temp_mean_prev_day",
                "precip_prev_day",
                "temp_max_prev_day",
            ],
            "categorical": ["facility_id"],
        },
    }

    val_rows = []
    best = None
    best_key = None

    for set_name, cols in feature_sets.items():
        for C in C_GRID:
            for weight in WEIGHTS:
                pipe = build_pipeline(
                    cols["numeric"],
                    cols["categorical"],
                    add_indicator=True,
                    C=C,
                    class_weight=weight,
                )
                X_cols = cols["numeric"] + cols["categorical"]
                pipe.fit(train[X_cols], train[LABEL])
                pred = pipe.predict(val[X_cols])
                m = metrics(val[LABEL], pred)
                row = {
                    "feature_set": set_name,
                    "C": C,
                    "class_weight": weight if weight is not None else "none",
                    "threshold": 0.5,
                    **{k: v for k, v in m.items() if k != "confusion_matrix"},
                }
                val_rows.append(row)
                # Tie-break: higher macro_f1, then fewer features (set order), then smaller C, then no weight.
                complexity = {"F1_core": 0, "F2_calendar_weather": 1, "F3_facility": 2}[set_name]
                weight_rank = 0 if weight is None else 1
                key = (m["macro_f1"], -complexity, -C, -weight_rank)
                if best is None or key > best_key:
                    best_key = key
                    best = {
                        "feature_set": set_name,
                        "cols": X_cols,
                        "numeric": cols["numeric"],
                        "categorical": cols["categorical"],
                        "C": C,
                        "class_weight": weight,
                        "pipeline": pipe,
                        "val_metrics": m,
                    }

    persistence_val = metrics(val[LABEL], persistence_predict(val, train))
    persistence_test = metrics(test[LABEL], persistence_predict(test, train))

    # Final test once with selected train-only pipeline.
    test_pred = best["pipeline"].predict(test[best["cols"]])
    logistic_test = metrics(test[LABEL], test_pred)

    return {
        "plan": "claude",
        "selection_metric": "validation_macro_f1",
        "selected": {
            "feature_set": best["feature_set"],
            "C": best["C"],
            "class_weight": best["class_weight"] if best["class_weight"] is not None else "none",
            "threshold": 0.5,
            "validation_macro_f1": best["val_metrics"]["macro_f1"],
            "validation_metrics": best["val_metrics"],
        },
        "persistence": {
            "validation_macro_f1": persistence_val["macro_f1"],
            "validation_metrics": persistence_val,
            "test_macro_f1": persistence_test["macro_f1"],
            "test_metrics": persistence_test,
        },
        "logistic_test": {
            "test_macro_f1": logistic_test["macro_f1"],
            "test_metrics": logistic_test,
        },
        "validation_grid": val_rows,
    }


def run_chatgpt_plan(df: pd.DataFrame) -> dict:
    train = df[df["split"] == "train"]
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]

    numeric = [
        "occupancy_23",
        "waiting_23",
        "present_23",
        "day_sin",
        "day_cos",
        "temp_mean_prev_day",
        "precip_prev_day",
        "temp_max_prev_day",
    ]
    categorical = ["facility_id", "month"]
    X_cols = numeric + categorical
    thresholds = [round(float(x), 2) for x in np.arange(0.30, 0.71, 0.05)]

    val_rows = []
    best = None
    best_key = None

    for C in C_GRID:
        for weight in WEIGHTS:
            pipe = build_pipeline(numeric, categorical, add_indicator=False, C=C, class_weight=weight)
            pipe.fit(train[X_cols], train[LABEL])
            proba = pipe.predict_proba(val[X_cols])[:, 1]
            for thr in thresholds:
                pred = score_threshold(proba, thr)
                m = metrics(val[LABEL], pred)
                row = {
                    "feature_set": "chatgpt_facility_month",
                    "C": C,
                    "class_weight": weight if weight is not None else "none",
                    "threshold": float(thr),
                    **{k: v for k, v in m.items() if k != "confusion_matrix"},
                }
                val_rows.append(row)
                # Tie-break: Macro-F1, then thr closer to 0.5, then smaller C, then no weight.
                thr_penalty = -abs(thr - 0.5)
                weight_rank = 0 if weight is None else 1
                key = (m["macro_f1"], thr_penalty, -C, -weight_rank)
                if best is None or key > best_key:
                    best_key = key
                    best = {
                        "C": C,
                        "class_weight": weight,
                        "threshold": float(thr),
                        "pipeline": pipe,
                        "val_metrics": m,
                    }

    persistence_val = metrics(val[LABEL], persistence_predict(val, train))
    persistence_test = metrics(test[LABEL], persistence_predict(test, train))

    test_proba = best["pipeline"].predict_proba(test[X_cols])[:, 1]
    test_pred = score_threshold(test_proba, best["threshold"])
    logistic_test = metrics(test[LABEL], test_pred)

    return {
        "plan": "chatgpt",
        "selection_metric": "validation_macro_f1",
        "selected": {
            "feature_set": "chatgpt_facility_month",
            "C": best["C"],
            "class_weight": best["class_weight"] if best["class_weight"] is not None else "none",
            "threshold": best["threshold"],
            "validation_macro_f1": best["val_metrics"]["macro_f1"],
            "validation_metrics": best["val_metrics"],
        },
        "persistence": {
            "validation_macro_f1": persistence_val["macro_f1"],
            "validation_metrics": persistence_val,
            "test_macro_f1": persistence_test["macro_f1"],
            "test_metrics": persistence_test,
        },
        "logistic_test": {
            "test_macro_f1": logistic_test["macro_f1"],
            "test_metrics": logistic_test,
        },
        "validation_grid": val_rows,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_frame()
    print("rows by split:", df["split"].value_counts().to_dict())

    claude = run_claude_plan(df)
    chatgpt = run_chatgpt_plan(df)

    for name, result in [("claude", claude), ("chatgpt", chatgpt)]:
        (OUT / f"{name}_results.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        pd.DataFrame(result["validation_grid"]).to_csv(OUT / f"{name}_validation_grid.csv", index=False)
        print(f"\n=== {name.upper()} ===")
        print(
            "persistence val Macro-F1:",
            result["persistence"]["validation_macro_f1"],
            "| test Macro-F1:",
            result["persistence"]["test_macro_f1"],
        )
        print(
            "selected:",
            result["selected"],
        )
        print("logistic TEST Macro-F1 (once):", result["logistic_test"]["test_macro_f1"])
        print("selected val metrics:", result["selected"]["validation_metrics"])
        print("selected test metrics:", result["logistic_test"]["test_metrics"])


if __name__ == "__main__":
    main()
