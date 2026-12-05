#!/usr/bin/env python3
"""Score direct-LLM predictions against the fixed Stage 2 test labels."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Scoring labels only — never provide this file to the LLM chat.
TEST_LABELED = Path(__file__).resolve().parent / "_score_labels_only.csv"
CLAUDE_PREDS = Path(__file__).resolve().parent / "claude_preds.csv"
CHATGPT_PREDS = Path(__file__).resolve().parent / "chatgpt_preds.csv"
OUT_COMPARISON = Path(__file__).resolve().parent / "comparison.csv"

# Stage 3 confirmation numbers (modeling-stage3 / prompts/modeling/comparison.md).
# Do not retune; cited for the comparison table only.
STAGE3_BASELINES = [
    ("Persistence", 0.836),
    ("Trained model (Claude logistic)", 0.923),
]


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def f1(precision: float, recall: float) -> float:
    if precision + recall == 0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def binary_metrics(y_true: list[int], y_pred: list[int]) -> dict[str, float]:
    tp = fp = tn = fn = 0
    for yt, yp in zip(y_true, y_pred):
        if yt == 1 and yp == 1:
            tp += 1
        elif yt == 0 and yp == 1:
            fp += 1
        elif yt == 0 and yp == 0:
            tn += 1
        else:
            fn += 1

    # Positive class
    pos_p = tp / (tp + fp) if (tp + fp) else 0.0
    pos_r = tp / (tp + fn) if (tp + fn) else 0.0
    pos_f1 = f1(pos_p, pos_r)

    # Negative class
    neg_p = tn / (tn + fn) if (tn + fn) else 0.0
    neg_r = tn / (tn + fp) if (tn + fp) else 0.0
    neg_f1 = f1(neg_p, neg_r)

    macro_f1 = 0.5 * (pos_f1 + neg_f1)
    acc = (tp + tn) / len(y_true) if y_true else 0.0
    return {
        "macro_f1": macro_f1,
        "positive_f1": pos_f1,
        "accuracy": acc,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def join_preds(truth: list[dict[str, str]], preds: list[dict[str, str]], name: str):
    truth_map = {
        (r["facility_id"], r["input_timestamp"]): int(float(r["overcrowded_next_08"]))
        for r in truth
    }
    pred_map = {
        (r["facility_id"], r["input_timestamp"]): int(r["prediction"]) for r in preds
    }
    keys = sorted(truth_map.keys())
    missing = [k for k in keys if k not in pred_map]
    extra = [k for k in pred_map if k not in truth_map]
    if missing or extra or len(pred_map) != 170 or len(truth_map) != 170:
        raise AssertionError(
            f"{name}: expected 170 matched rows; "
            f"truth={len(truth_map)} preds={len(pred_map)} "
            f"missing={len(missing)} extra={len(extra)}"
        )
    y_true = [truth_map[k] for k in keys]
    y_pred = [pred_map[k] for k in keys]
    assert len(y_true) == 170
    return binary_metrics(y_true, y_pred)


def main() -> None:
    truth = load_csv(TEST_LABELED)
    assert len(truth) == 170

    claude = join_preds(truth, load_csv(CLAUDE_PREDS), "Direct Claude")
    chatgpt = join_preds(truth, load_csv(CHATGPT_PREDS), "Direct ChatGPT")

    rows = list(STAGE3_BASELINES) + [
        ("Direct Claude", round(claude["macro_f1"], 3)),
        ("Direct ChatGPT", round(chatgpt["macro_f1"], 3)),
    ]

    with OUT_COMPARISON.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["method", "test_macro_f1"])
        for method, score in rows:
            w.writerow([method, f"{score:.3f}"])

    print("Wrote", OUT_COMPARISON)
    for method, score in rows:
        print(f"  {method}: {score:.3f}")
    print(
        "Direct Claude extras:",
        {k: claude[k] for k in ("positive_f1", "accuracy", "tp", "fp", "tn", "fn")},
    )
    print(
        "Direct ChatGPT extras:",
        {k: chatgpt[k] for k in ("positive_f1", "accuracy", "tp", "fp", "tn", "fn")},
    )


if __name__ == "__main__":
    main()
