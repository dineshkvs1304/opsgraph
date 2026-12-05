"""Golden dataset evaluation and regression gate tests for OpsGraph."""

from pathlib import Path

from opsgraph.evaluation import (
    check_regression_thresholds,
    get_default_golden_cases,
    load_golden_dataset,
    run_golden_evaluation,
    save_golden_dataset,
    write_evaluation_reports,
)


def test_golden_dataset_has_at_least_30_cases_and_roundtrips(tmp_path: Path) -> None:
    cases = get_default_golden_cases()
    assert len(cases) >= 30

    out_file = save_golden_dataset(cases, tmp_path / "golden_cases.json")
    reloaded = load_golden_dataset(out_file)
    assert len(reloaded) == len(cases)
    assert reloaded[0].case_id == "GOLD-01"


async def test_full_golden_evaluation_passes_regression_gate(tmp_path: Path) -> None:
    report = await run_golden_evaluation()
    assert report["summary"]["total_cases"] == 32

    failures = check_regression_thresholds(report)
    assert failures == [], f"Regression failures: {failures}"

    json_path = tmp_path / "latest_eval.json"
    md_path = tmp_path / "latest_eval.md"
    write_evaluation_reports(report, json_path=json_path, markdown_path=md_path)
    assert json_path.exists()
    assert md_path.exists()
    assert "OpsGraph Golden Evaluation Report" in md_path.read_text(encoding="utf-8")