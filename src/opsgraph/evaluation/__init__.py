"""Golden dataset, metrics, evaluation harness, and regression gates for OpsGraph."""

from opsgraph.evaluation.evaluator import run_golden_evaluation, write_evaluation_reports
from opsgraph.evaluation.golden_dataset import (
    GoldenCase,
    get_default_golden_cases,
    load_golden_dataset,
    save_golden_dataset,
)
from opsgraph.evaluation.metrics import (
    aggregate_case_metrics,
    compute_classification_metrics,
    compute_response_groundedness,
    compute_tool_selection_accuracy,
)
from opsgraph.evaluation.regression import DEFAULT_THRESHOLDS, check_regression_thresholds

__all__ = [
    "DEFAULT_THRESHOLDS",
    "GoldenCase",
    "aggregate_case_metrics",
    "check_regression_thresholds",
    "compute_classification_metrics",
    "compute_response_groundedness",
    "compute_tool_selection_accuracy",
    "get_default_golden_cases",
    "load_golden_dataset",
    "run_golden_evaluation",
    "save_golden_dataset",
    "write_evaluation_reports",
]