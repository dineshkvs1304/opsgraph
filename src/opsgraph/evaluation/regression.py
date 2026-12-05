"""Regression gate checking evaluation metrics against minimum quality thresholds."""

from typing import Any

DEFAULT_THRESHOLDS: dict[str, float] = {
    "classification_accuracy": 0.90,
    "priority_accuracy": 0.90,
    "routing_accuracy": 0.90,
    "tool_selection_accuracy": 0.90,
    "tool_execution_success_rate": 0.95,
    "groundedness": 0.85,
}


def check_regression_thresholds(
    report: dict[str, Any],
    thresholds: dict[str, float] | None = None,
) -> list[str]:
    """Return a list of threshold violation messages (empty list means regression passed)."""
    limits = thresholds or DEFAULT_THRESHOLDS
    s = report["summary"]

    actuals = {
        "classification_accuracy": float(s["classification"]["accuracy"]),
        "priority_accuracy": float(s["priority_accuracy"]),
        "routing_accuracy": float(s["workflow"]["routing_accuracy"]),
        "tool_selection_accuracy": float(s["tools"]["selection_accuracy"]),
        "tool_execution_success_rate": float(s["tools"]["execution_success_rate"]),
        "groundedness": float(s["response"]["groundedness"]),
    }

    failures: list[str] = []
    for metric_name, min_val in limits.items():
        actual = actuals.get(metric_name, 0.0)
        if actual < min_val:
            failures.append(
                f"Regression failure: {metric_name}={actual:.4f} < threshold {min_val:.4f}"
            )
    return failures