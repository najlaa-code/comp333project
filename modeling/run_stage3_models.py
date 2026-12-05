"""Stage 3 modeling: persistence + logistic regression (Claude and ChatGPT plans).

Select on validation Macro-F1 only; score test once per plan.
Also runs ChatGPT ablations (month vs threshold) and optional bootstrap CIs.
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
# C=100 added after review to confirm the grid edge is not binding.
C_GRID = [0.01, 0.1, 1.0, 10.0, 100.0]
WEIGHTS = [None, "balanced"]
THRESHOLDS = [round(float(x), 2) for x in np.arange(0.30, 0.71, 0.05)]
NUMERIC_CORE = [
    "occupancy_23",
    "waiting_23",
    "present_23",
    "day_sin",
    "day_cos",
    "temp_mean_prev_day",
    "precip_prev_day",
    "temp_max_prev_day",
]


def load_frame() -> pd.DataFrame:
    df = pd.read_csv(CSV, dtype={"facility_id": str}, parse_dates=["input_timestamp", "target_timestamp"])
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


def select_on_grid(
    train: pd.DataFrame,
    val: pd.DataFrame,
    *,
    numeric: list[str],
    categorical: list[str],
    add_indicator: bool,
    thresholds: list[float],
    feature_set_name: str,
) -> tuple[dict, list[dict]]:
    X_cols = numeric + categorical
    val_rows: list[dict] = []
    best = None
    best_key = None
    for C in C_GRID:
        for weight in WEIGHTS:
            pipe = build_pipeline(
                numeric, categorical, add_indicator=add_indicator, C=C, class_weight=weight
            )
            pipe.fit(train[X_cols], train[LABEL])
            if len(thresholds) == 1 and thresholds[0] == 0.5:
                pred = pipe.predict(val[X_cols])
                thr_iter = [0.5]
                proba = None
            else:
                proba = pipe.predict_proba(val[X_cols])[:, 1]
                thr_iter = thresholds
            for thr in thr_iter:
                if proba is None:
                    yhat = pred
                else:
                    yhat = score_threshold(proba, thr)
                m = metrics(val[LABEL], yhat)
                row = {
                    "feature_set": feature_set_name,
                    "C": C,
                    "class_weight": weight if weight is not None else "none",
                    "threshold": float(thr),
                    **{k: v for k, v in m.items() if k != "confusion_matrix"},
                }
                val_rows.append(row)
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
                        "cols": X_cols,
                        "val_metrics": m,
                    }
    assert best is not None
    return best, val_rows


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
            "numeric": NUMERIC_CORE,
            "categorical": [],
        },
        "F3_facility": {
            "numeric": NUMERIC_CORE,
            "categorical": ["facility_id"],
        },
    }

    val_rows: list[dict] = []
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

    assert best is not None
    persistence_val = metrics(val[LABEL], persistence_predict(val, train))
    persistence_test = metrics(test[LABEL], persistence_predict(test, train))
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
        "_best_pipeline": best["pipeline"],
        "_best_cols": best["cols"],
        "_test_pred": test_pred.tolist(),
        "_persist_test_pred": persistence_predict(test, train).tolist(),
        "_y_test": test[LABEL].astype(int).tolist(),
    }


def run_chatgpt_plan(df: pd.DataFrame) -> dict:
    train = df[df["split"] == "train"]
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]

    best, val_rows = select_on_grid(
        train,
        val,
        numeric=NUMERIC_CORE,
        categorical=["facility_id", "month"],
        add_indicator=False,
        thresholds=THRESHOLDS,
        feature_set_name="chatgpt_facility_month",
    )

    persistence_val = metrics(val[LABEL], persistence_predict(val, train))
    persistence_test = metrics(test[LABEL], persistence_predict(test, train))
    test_proba = best["pipeline"].predict_proba(test[best["cols"]])[:, 1]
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


def run_chatgpt_ablations(df: pd.DataFrame) -> dict:
    """Isolate month vs threshold as causes of ChatGPT plan overfit."""
    train = df[df["split"] == "train"]
    val = df[df["split"] == "validation"]
    test = df[df["split"] == "test"]

    # A: keep month, fix threshold at 0.5
    best_a, _ = select_on_grid(
        train,
        val,
        numeric=NUMERIC_CORE,
        categorical=["facility_id", "month"],
        add_indicator=False,
        thresholds=[0.5],
        feature_set_name="chatgpt_month_fixed_thr",
    )
    test_pred_a = best_a["pipeline"].predict(test[best_a["cols"]])
    test_a = metrics(test[LABEL], test_pred_a)

    # B: drop month, keep tuned threshold grid
    best_b, _ = select_on_grid(
        train,
        val,
        numeric=NUMERIC_CORE,
        categorical=["facility_id"],
        add_indicator=False,
        thresholds=THRESHOLDS,
        feature_set_name="chatgpt_no_month_tuned_thr",
    )
    test_proba_b = best_b["pipeline"].predict_proba(test[best_b["cols"]])[:, 1]
    test_pred_b = score_threshold(test_proba_b, best_b["threshold"])
    test_b = metrics(test[LABEL], test_pred_b)

    return {
        "month_fixed_threshold_0.5": {
            "C": best_a["C"],
            "class_weight": best_a["class_weight"] if best_a["class_weight"] is not None else "none",
            "threshold": best_a["threshold"],
            "validation_macro_f1": best_a["val_metrics"]["macro_f1"],
            "test_macro_f1": test_a["macro_f1"],
        },
        "no_month_tuned_threshold": {
            "C": best_b["C"],
            "class_weight": best_b["class_weight"] if best_b["class_weight"] is not None else "none",
            "threshold": best_b["threshold"],
            "validation_macro_f1": best_b["val_metrics"]["macro_f1"],
            "test_macro_f1": test_b["macro_f1"],
        },
    }


def bootstrap_macro_f1(y_true, y_pred, *, n_boot: int = 2000, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    n = len(y_true)
    scores = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        scores.append(f1_score(y_true[idx], y_pred[idx], average="macro", zero_division=0))
    lo, hi = np.quantile(scores, [0.025, 0.975])
    return {
        "point": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "ci95_low": round(float(lo), 4),
        "ci95_high": round(float(hi), 4),
        "n_boot": n_boot,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_frame()
    print("rows by split:", df["split"].value_counts().to_dict())

    claude = run_claude_plan(df)
    chatgpt = run_chatgpt_plan(df)
    ablations = run_chatgpt_ablations(df)
    bootstrap = {
        "persistence": bootstrap_macro_f1(claude["_y_test"], claude["_persist_test_pred"]),
        "claude_logistic": bootstrap_macro_f1(claude["_y_test"], claude["_test_pred"]),
    }

    for name, result in [("claude", claude), ("chatgpt", chatgpt)]:
        public = {k: v for k, v in result.items() if not k.startswith("_")}
        (OUT / f"{name}_results.json").write_text(json.dumps(public, indent=2), encoding="utf-8")
        pd.DataFrame(result["validation_grid"]).to_csv(OUT / f"{name}_validation_grid.csv", index=False)
        print(f"\n=== {name.upper()} ===")
        print(
            "persistence val Macro-F1:",
            result["persistence"]["validation_macro_f1"],
            "| test Macro-F1:",
            result["persistence"]["test_macro_f1"],
        )
        print("selected:", result["selected"])
        print("logistic TEST Macro-F1 (once):", result["logistic_test"]["test_macro_f1"])

    (OUT / "chatgpt_ablations.json").write_text(json.dumps(ablations, indent=2), encoding="utf-8")
    (OUT / "test_bootstrap_macro_f1.json").write_text(json.dumps(bootstrap, indent=2), encoding="utf-8")
    print("\n=== CHATGPT ABLATIONS (val Macro-F1) ===")
    for k, v in ablations.items():
        print(k, v)
    print("\n=== TEST BOOTSTRAP 95% CI ===")
    print(bootstrap)


if __name__ == "__main__":
    main()
