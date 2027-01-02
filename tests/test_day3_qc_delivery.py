"""Regression tests for the Day 3 evidence QC delivery."""

from datetime import datetime

from day3_qc_delivery import (
    build_exceptions,
    build_provenance,
    run_day3,
)
from pharmaceutical_evidence_integration import (
    run_integration,
    load_csv,
    EVIDENCE_FILE,
    SOURCE_FILE,
)


def get_provenance():
    evidence = load_csv(EVIDENCE_FILE)
    sources = load_csv(SOURCE_FILE)
    integration = run_integration()

    review_map = {
        result["evidence_id"]: result.get("review_required", True)
        for result in integration["qc_engine_compatibility"].get("results", [])
        if result.get("evidence_id")
    }

    return build_provenance(
        evidence,
        sources,
        processing_timestamp_utc="2026-12-22T12:00:00+00:00",
        review_by_id=review_map,
    )


def test_day3_exceptions_include_intentional_negative_record():
    exceptions = build_exceptions(run_integration())
    assert any(
        row["record_id"] == "EV-008"
        and row["exception_type"] == "SCHEMA_VALIDATION_FAILURE"
        for row in exceptions
    )


def test_day3_provenance_preserves_all_evidence_ids():
    evidence = load_csv(EVIDENCE_FILE)
    provenance = get_provenance()
    assert len(provenance) == len(evidence)
    assert {row["evidence_id"] for row in provenance} == {
        row["evidence_id"] for row in evidence
    }


def test_record_classifications_are_explicit():
    classifications = {
        row["evidence_id"]: row["record_classification"]
        for row in get_provenance()
    }

    for evidence_id in [
        "EV-001", "EV-002", "EV-003",
        "EV-004", "EV-005", "EV-006",
    ]:
        assert classifications[evidence_id] == "SOURCE_BACKED_LITERATURE"

    assert classifications["EV-007"] == "SOURCE_BACKED_METHODOLOGY"
    assert classifications["EV-008"] == "NEGATIVE_TEST_FIXTURE"


def test_no_synthetic_records_are_invented():
    assert sum(
        row["record_classification"] == "SYNTHETIC_TEST_RECORD"
        for row in get_provenance()
    ) == 0


def test_provenance_has_valid_processing_timestamps():
    for row in get_provenance():
        timestamp = datetime.fromisoformat(
            row["processing_timestamp_utc"]
        )
        assert timestamp.tzinfo is not None


def test_provenance_contains_human_review_and_restrictions():
    provenance = get_provenance()

    negative_record = next(
        row for row in provenance if row["evidence_id"] == "EV-008"
    )
    scientific_records = [
        row for row in provenance if row["evidence_id"] != "EV-008"
    ]

    assert all(
        row["human_review_status"] == "REQUIRES_HUMAN_REVIEW"
        for row in scientific_records
    )
    assert negative_record["human_review_status"] == "NOT_APPLICABLE_TEST_FIXTURE"
    assert "testing only" in negative_record["usage_restrictions"].lower()


def test_day3_integration_does_not_claim_scientific_conclusion():
    integration = run_integration()
    assert integration["scientific_conclusion"] is None
    assert integration["data_integrity"]["original_ids_preserved"] is True
    assert integration["data_integrity"]["source_provenance_preserved"] is True
    assert integration["data_integrity"]["contradictions_automatically_resolved"] is False

def test_day3_outputs_are_generated(tmp_path):
    run_day3(tmp_path)

    expected = [
        "day3_qc_results.json",
        "day3_exceptions.csv",
        "day3_provenance.csv",
        "DAY_3_QC_REPORT.md",
        "DAY_3_HANDOVER_FOR_AMAN.md",
    ]
    assert all((tmp_path / name).is_file() for name in expected)


def test_generated_outputs_document_integration_gaps(tmp_path):
    run_day3(tmp_path)

    report = (tmp_path / "DAY_3_QC_REPORT.md").read_text(
        encoding="utf-8"
    )
    handover = (
        tmp_path / "DAY_3_HANDOVER_FOR_AMAN.md"
    ).read_text(encoding="utf-8")

    assert "Integration gaps" in report
    assert "AI/ML team" in handover
    assert "Required next actions and sign-off" in handover
