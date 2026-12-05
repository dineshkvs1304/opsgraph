"""Evaluation metric calculations for classification, tools, workflow, and responses."""

from typing import Any


def compute_classification_metrics(
    y_true: list[str],
    y_pred: list[str],
) -> dict[str, float]:
    """Compute accuracy, macro precision, macro recall, and macro F1."""
    if not y_true or len(y_true) != len(y_pred):
        return {"accuracy": 0.0, "macro_precision": 0.0, "macro_recall": 0.0, "macro_f1": 0.0}

    total = len(y_true)
    accuracy = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == p) / total

    labels = sorted(set(y_true) | set(y_pred))
    precisions: list[float] = []
    recalls: list[float] = []
    f1s: list[float] = []

    for label in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == label and p == label)
        fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t != label and p == label)
        fn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == label and p != label)

        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0

        precisions.append(prec)
        recalls.append(rec)
        f1s.append(f1)

    n_labels = max(1, len(labels))
    return {
        "accuracy": round(accuracy, 4),
        "macro_precision": round(sum(precisions) / n_labels, 4),
        "macro_recall": round(sum(recalls) / n_labels, 4),
        "macro_f1": round(sum(f1s) / n_labels, 4),
    }


def compute_tool_selection_accuracy(
    expected_tools: list[str],
    actual_tools: list[str],
) -> float:
    """Return fraction of expected tools that were actually invoked."""
    if not expected_tools:
        return 1.0 if not actual_tools else 0.0
    actual_set = set(actual_tools)
    hits = sum(1 for tool in expected_tools if tool in actual_set)
    return round(hits / len(expected_tools), 4)


def compute_response_groundedness(
    response_text: str,
    expected_keywords: list[str],
) -> float:
    """Measure keyword evidence coverage in the generated response."""
    if not expected_keywords:
        return 1.0 if response_text.strip() else 0.0
    lower = response_text.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in lower)
    return round(hits / len(expected_keywords), 4)


def aggregate_case_metrics(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-case evaluation records into a full summary report."""
    n = max(1, len(case_results))
    cat_true = [str(r["expected_category"]) for r in case_results]
    cat_pred = [str(r["actual_category"]) for r in case_results]
    pri_true = [str(r["expected_priority"]) for r in case_results]
    pri_pred = [str(r["actual_priority"]) for r in case_results]

    routing_correct = sum(1 for r in case_results if r["action_match"]) / n
    completion_rate = sum(1 for r in case_results if r["completed_or_clarified"]) / n
    avg_tool_sel = sum(float(r["tool_selection_accuracy"]) for r in case_results) / n
    avg_tool_exec = sum(float(r["tool_execution_success_rate"]) for r in case_results) / n
    avg_grounded = sum(float(r["groundedness"]) for r in case_results) / n

    return {
        "total_cases": len(case_results),
        "classification": compute_classification_metrics(cat_true, cat_pred),
        "priority_accuracy": compute_classification_metrics(pri_true, pri_pred)["accuracy"],
        "workflow": {
            "completion_rate": round(completion_rate, 4),
            "routing_accuracy": round(routing_correct, 4),
        },
        "tools": {
            "selection_accuracy": round(avg_tool_sel, 4),
            "execution_success_rate": round(avg_tool_exec, 4),
        },
        "response": {
            "groundedness": round(avg_grounded, 4),
        },
    }