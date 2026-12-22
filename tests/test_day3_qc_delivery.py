"""Regression tests for the Day 3 evidence QC delivery."""
from day3_qc_delivery import build_exceptions, build_provenance, run_day3
from pharmaceutical_evidence_integration import run_integration, load_csv, EVIDENCE_FILE, SOURCE_FILE


def test_day3_exceptions_include_intentional_negative_record():
    integration = run_integration()
    exceptions = build_exceptions(integration)
    assert any(
        row["record_id"] == "EV-008"
        and row["exception_type"] == "SCHEMA_VALIDATION_FAILURE"
        for row in exceptions
    )


def test_day3_provenance_preserves_all_evidence_ids():
    evidence = load_csv(EVIDENCE_FILE)
    sources = load_csv(SOURCE_FILE)
    provenance = build_provenance(evidence, sources)
    assert len(provenance) == len(evidence)
    assert {row["evidence_id"] for row in provenance} == {
        row["evidence_id"] for row in evidence
    }


def test_day3_integration_does_not_claim_scientific_conclusion():
    integration = run_integration()
    assert integration["scientific_conclusion"] is None
    assert integration["data_integrity"]["original_ids_preserved"] is True
    assert integration["data_integrity"]["source_provenance_preserved"] is True
    assert integration["data_integrity"]["contradictions_automatically_resolved"] is False


def test_day3_outputs_are_generated():
    run_day3()
    from day3_qc_delivery import OUTPUT_DIR
    expected = [
        "day3_qc_results.json",
        "day3_exceptions.csv",
        "day3_provenance.csv",
        "DAY_3_QC_REPORT.md",
        "DAY_3_HANDOVER_FOR_AMAN.md",
    ]
    assert all((OUTPUT_DIR / name).is_file() for name in expected)
