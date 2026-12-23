"""Evaluation harness: run classification against a dataset and report F1 metrics."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from sklearn.metrics import classification_report, confusion_matrix, f1_score

RESULTS_DIR = Path(__file__).resolve().parent / "results"
DATASETS_DIR = Path(__file__).resolve().parent / "datasets"
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def load_dataset(name: str) -> list[dict]:
    path = DATASETS_DIR / f"{name}.json"
    if not path.exists():
        print(f"Dataset not found: {path}")
        sys.exit(1)
    return json.loads(path.read_text(encoding="utf-8"))


def run_evaluation(dataset: list[dict], prompt_version: str) -> dict:
    from app.classifier import classify_message

    y_true, y_pred = [], []
    details = []

    for item in dataset:
        message = item["message"]
        expected = item["expected"]
        predicted, confidence = classify_message(message)
        y_true.append(expected)
        y_pred.append(predicted)
        details.append({
            "message": message[:80],
            "expected": expected,
            "predicted": predicted,
            "confidence": confidence,
            "correct": expected == predicted,
        })

    labels = sorted(set(y_true + y_pred))
    report = classification_report(y_true, y_pred, labels=labels, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    f1_macro = f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    f1_weighted = f1_score(y_true, y_pred, labels=labels, average="weighted", zero_division=0)

    return {
        "prompt_version": prompt_version,
        "timestamp": datetime.now().isoformat(),
        "dataset_size": len(dataset),
        "accuracy": report.get("accuracy", 0),
        "f1_macro": round(f1_macro, 4),
        "f1_weighted": round(f1_weighted, 4),
        "per_category": {
            label: {
                "precision": round(report[label]["precision"], 4),
                "recall": round(report[label]["recall"], 4),
                "f1": round(report[label]["f1-score"], 4),
                "support": report[label]["support"],
            }
            for label in labels
            if label in report
        },
        "confusion_matrix": {"labels": labels, "matrix": cm.tolist()},
        "details": details,
    }


def save_results(result: dict, prompt_version: str, dataset_name: str):
    RESULTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{prompt_version}_{dataset_name}_{ts}.json"
    path = RESULTS_DIR / filename
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Results saved: {path}")
    return path


def compare_with_previous(result: dict, prompt_version: str, dataset_name: str):
    if not RESULTS_DIR.exists():
        return
    prev_files = sorted(
        [f for f in RESULTS_DIR.glob(f"*_{dataset_name}_*.json") if prompt_version not in f.name],
        reverse=True,
    )
    if not prev_files:
        return
    prev = json.loads(prev_files[0].read_text(encoding="utf-8"))
    delta_macro = result["f1_macro"] - prev["f1_macro"]
    delta_weighted = result["f1_weighted"] - prev["f1_weighted"]
    sign = lambda v: f"+{v:.4f}" if v >= 0 else f"{v:.4f}"
    print(f"\n--- Delta vs {prev['prompt_version']} ---")
    print(f"  F1 Macro:    {sign(delta_macro)}")
    print(f"  F1 Weighted: {sign(delta_weighted)}")


def print_summary(result: dict):
    print(f"\n=== Evaluation: {result['prompt_version']} ===")
    print(f"Dataset size: {result['dataset_size']}")
    print(f"F1 Macro:    {result['f1_macro']:.4f}  (target ≥ 0.90)")
    print(f"F1 Weighted: {result['f1_weighted']:.4f}  (target ≥ 0.92)")
    print(f"\nPer-category:")
    for cat, metrics in result["per_category"].items():
        print(f"  {cat:12s}  P={metrics['precision']:.2f}  R={metrics['recall']:.2f}  F1={metrics['f1']:.2f}  n={metrics['support']}")
    cm = result["confusion_matrix"]
    print(f"\nConfusion Matrix ({' | '.join(cm['labels'])}):")
    for row in cm["matrix"]:
        print("  " + "  ".join(f"{v:3d}" for v in row))


def main():
    parser = argparse.ArgumentParser(description="Evaluation harness for classification")
    parser.add_argument("--prompt", required=True, help="Prompt version (e.g. v1)")
    parser.add_argument("--dataset", default="tuning", help="Dataset name: tuning or holdout")
    args = parser.parse_args()

    dataset = load_dataset(args.dataset)
    result = run_evaluation(dataset, args.prompt)
    print_summary(result)
    save_results(result, args.prompt, args.dataset)
    compare_with_previous(result, args.prompt, args.dataset)


if __name__ == "__main__":
    main()
