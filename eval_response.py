"""LLM-as-judge evaluation: scores the RESPONSE quality, not just classification.

For each test case, runs the full workflow (classify → handle → collect → validate → respond)
and uses GPT-4o as a judge to score the response against a rubric.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from app.graph import workflow
from app.llm import chat_completion
from app.models import GraphState

DATASETS_DIR = Path(__file__).resolve().parent / "datasets"
RESULTS_DIR = Path(__file__).resolve().parent / "results"

JUDGE_SYSTEM_PROMPT = """\
You are an expert evaluator for a B2B customer service chatbot for an optics/lens company.
Score the chatbot's response on 4 dimensions. Each dimension is 1-5.

Dimensions:
1. **Relevance** (1-5): Does the response address the customer's intent? Is the correct category handler invoked?
2. **Completeness** (1-5): Does the response include all necessary information? For field collection: are the right fields requested? For info queries: is the answer complete?
3. **Accuracy** (1-5): Are facts correct? Are product names, policies, field names accurate? No hallucinated information?
4. **Tone** (1-5): Is the response professional, polite, and appropriate for B2B Korean customer service?

Return ONLY a JSON object with this exact format (no markdown):
{"relevance": <1-5>, "completeness": <1-5>, "accuracy": <1-5>, "tone": <1-5>, "reasoning": "<1-2 sentence explanation>"}
"""


def load_response_testcases(path: str) -> list[dict]:
    p = Path(path) if Path(path).is_absolute() else DATASETS_DIR / path
    if not p.exists():
        print(f"Test cases not found: {p}")
        sys.exit(1)
    return json.loads(p.read_text(encoding="utf-8"))


def run_workflow_for_case(case: dict) -> dict:
    messages = case.get("messages", [{"role": "user", "content": case["message"]}])
    state = GraphState(messages=messages, category="", collected_fields={}, missing_fields=[], validated=False, consent_given=False, response="")

    for i, msg in enumerate(messages):
        if msg["role"] != "user":
            continue
        state["messages"] = messages[: i + 1]
        if i > 0:
            pass
        result = workflow.invoke(state)
        state = dict(result)

    return {
        "category": state.get("category", ""),
        "response": state.get("response", ""),
        "missing_fields": state.get("missing_fields", []),
        "validated": state.get("validated", False),
        "collected_fields": state.get("collected_fields", {}),
    }


def judge_response(case: dict, result: dict) -> dict:
    user_prompt = (
        f"Customer message: {case['message']}\n"
        f"Expected category: {case['expected_category']}\n"
        f"Actual category: {result['category']}\n"
        f"Expected behavior: {case['expected_behavior']}\n"
        f"Chatbot response: {result['response']}\n"
        f"Missing fields: {result['missing_fields']}\n"
        f"Collected fields: {result['collected_fields']}\n"
        f"Validated: {result['validated']}"
    )
    raw = chat_completion(
        [{"role": "system", "content": JUDGE_SYSTEM_PROMPT}, {"role": "user", "content": user_prompt}],
        temperature=0,
        max_tokens=200,
    )
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        scores = json.loads(raw)
    except json.JSONDecodeError:
        scores = {"relevance": 0, "completeness": 0, "accuracy": 0, "tone": 0, "reasoning": f"Parse error: {raw[:100]}"}
    return scores


def main():
    parser = argparse.ArgumentParser(description="LLM-as-judge response evaluation")
    parser.add_argument("--dataset", default="response_eval.json", help="Response eval dataset")
    parser.add_argument("--prompt", default="v4", help="Prompt version label")
    args = parser.parse_args()

    cases = load_response_testcases(args.dataset)
    all_results = []

    for i, case in enumerate(cases):
        print(f"[{i+1}/{len(cases)}] {case['message'][:50]}...", end=" ")
        result = run_workflow_for_case(case)
        scores = judge_response(case, result)
        entry = {
            "message": case["message"],
            "expected_category": case["expected_category"],
            "actual_category": result["category"],
            "category_correct": case["expected_category"] == result["category"],
            "response": result["response"],
            "scores": scores,
            "avg_score": round(sum(scores.get(d, 0) for d in ["relevance", "completeness", "accuracy", "tone"]) / 4, 2),
        }
        all_results.append(entry)
        print(f"avg={entry['avg_score']:.1f}  cat={'OK' if entry['category_correct'] else 'MISS'}")

    dims = ["relevance", "completeness", "accuracy", "tone"]
    dim_avgs = {d: round(sum(r["scores"].get(d, 0) for r in all_results) / len(all_results), 2) for d in dims}
    overall_avg = round(sum(r["avg_score"] for r in all_results) / len(all_results), 2)
    cat_accuracy = round(sum(1 for r in all_results if r["category_correct"]) / len(all_results), 4)

    summary = {
        "prompt_version": args.prompt,
        "timestamp": datetime.now().isoformat(),
        "dataset": args.dataset,
        "num_cases": len(cases),
        "category_accuracy": cat_accuracy,
        "dimension_averages": dim_avgs,
        "overall_average": overall_avg,
        "details": all_results,
    }

    print(f"\n=== Response Evaluation: {args.prompt} ===")
    print(f"Cases: {len(cases)}  Category Accuracy: {cat_accuracy:.2%}")
    for d in dims:
        print(f"  {d:14s}: {dim_avgs[d]:.2f} / 5.00")
    print(f"  {'overall':14s}: {overall_avg:.2f} / 5.00")

    RESULTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = RESULTS_DIR / f"response_{args.prompt}_{ts}.json"
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResults saved: {path}")


if __name__ == "__main__":
    main()
