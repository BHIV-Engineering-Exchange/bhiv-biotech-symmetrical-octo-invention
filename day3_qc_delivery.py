
"""Generate Day 3 pharmaceutical evidence QC delivery outputs."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from pharmaceutical_evidence_integration import (
    ROOT,
    EVIDENCE_FILE,
    SOURCE_FILE,
    run_integration,
    load_csv,
)

OUTPUT_DIR = ROOT / "day3_output"


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fieldnames, extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)


def classify_record(item, source):
    note = (
        str(item.get("provenance_note", "")) + " "
        + str(source.get("provenance_note", ""))
    ).lower()
    category = str(item.get("evidence_category", "")).upper()

    if "negative test record" in note or category == "UNSUPPORTED_CLAIM":
        return "NEGATIVE_TEST_FIXTURE"

    if "synthetic" in note or "synthetic test" in note:
        return "SYNTHETIC_TEST_RECORD"

    if category == "METHODOLOGY":
        return (
            "SOURCE_BACKED_METHODOLOGY"
            if source else "UNVERIFIED_METHODOLOGY"
        )

    if source:
        return "SOURCE_BACKED_LITERATURE"

    return "UNVERIFIED_SOURCE"


def usage_restriction(classification):
    restrictions = {
        "SOURCE_BACKED_LITERATURE": (
            "Research context only. Verify the original publication, "
            "source details, and interpretation; human review is required."
        ),
        "SOURCE_BACKED_METHODOLOGY": (
            "Use for evidence-methodology context only; not as evidence "
            "of therapeutic efficacy or safety."
        ),
        "NEGATIVE_TEST_FIXTURE": (
            "Validation testing only. Never treat as accepted scientific "
            "evidence or use for research conclusions."
        ),
        "SYNTHETIC_TEST_RECORD": (
            "Software testing only. Not real-world scientific evidence."
        ),
        "UNVERIFIED_METHODOLOGY": (
            "Do not rely on this record until its source is verified."
        ),
        "UNVERIFIED_SOURCE": (
            "Do not rely on this record until its source is verified."
        ),
    }
    return restrictions[classification]


def build_exceptions(integration):
    exceptions = []

    for result in integration["framework_schema_validation"]["results"]:
        if not result["valid"]:
            exceptions.append({
                "exception_type": "SCHEMA_VALIDATION_FAILURE",
                "record_id": result.get("evidence_id", ""),
                "source_id": result.get("source_id", ""),
                "severity": "REVIEW",
                "details": " | ".join(result.get("errors", [])),
                "handling": (
                    "Retain as an explicitly labelled negative test record; "
                    "do not treat as accepted evidence."
                ),
            })

    for issue in integration["traceability"]["issues"]:
        exceptions.append({
            "exception_type": issue.get("type", "TRACEABILITY_ISSUE"),
            "record_id": issue.get("record_id", ""),
            "source_id": issue.get("reference", ""),
            "severity": "REVIEW",
            "details": f"Unresolved reference: {issue.get('reference', '')}",
            "handling": (
                "Investigate against the source registers; do not infer a link."
            ),
        })

    return exceptions


def build_provenance(
    evidence, sources, processing_timestamp_utc=None, review_by_id=None
):
    processing_timestamp_utc = (
        processing_timestamp_utc
        or datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    review_by_id = review_by_id or {}
    source_by_id = {row["source_id"]: row for row in sources}

    rows = []
    for item in evidence:
        source = source_by_id.get(item.get("source_id"), {})
        classification = classify_record(item, source)
        review_required = review_by_id.get(
            item.get("evidence_id"), True
        )

        rows.append({
            "evidence_id": item.get("evidence_id", ""),
            "source_id": item.get("source_id", ""),
            "concept": item.get("concept", ""),
            "evidence_category": item.get("evidence_category", ""),
            "record_classification": classification,
            "human_review_status": (
                "NOT_APPLICABLE_TEST_FIXTURE"
                if classification == "NEGATIVE_TEST_FIXTURE"
                else (
                    "REQUIRES_HUMAN_REVIEW"
                    if review_required
                    else "NOT_FLAGGED_BY_READINESS_CHECK"
                )
            ),
            "usage_restrictions": usage_restriction(classification),
            "processing_timestamp_utc": processing_timestamp_utc,
            "source_title": source.get("title", ""),
            "authors_or_organization": source.get(
                "authors_or_organization", ""
            ),
            "publication_year": source.get("publication_year", ""),
            "source_type": source.get("source_type", ""),
            "url_or_identifier": source.get("url_or_identifier", ""),
            "access_date": source.get("access_date", ""),
            "version": source.get("version", ""),
            "evidence_provenance_note": item.get("provenance_note", ""),
            "source_provenance_note": source.get("provenance_note", ""),
        })

    return rows


def build_review_map(integration):
    review_map = {}
    results = integration["qc_engine_compatibility"].get("results", [])

    for result in results:
        evidence_id = result.get("evidence_id")
        if evidence_id:
            review_map[evidence_id] = bool(
                result.get("review_required", True)
            )

    return review_map


def build_report(integration, exceptions, provenance):
    counts = integration["record_counts"]
    schema = integration["framework_schema_validation"]
    qc = integration["qc_engine_compatibility"]
    routing = integration["evidence_routing"]

    classifications = {}
    for row in provenance:
        key = row["record_classification"]
        classifications[key] = classifications.get(key, 0) + 1

    synthetic_count = classifications.get("SYNTHETIC_TEST_RECORD", 0)
    review_count = sum(
        row["human_review_status"] == "REQUIRES_HUMAN_REVIEW"
        for row in provenance
    )

    return f"""# Day 3 Pharmaceutical Evidence QC Report

## Processing summary

- Run timestamp (UTC): {provenance[0]["processing_timestamp_utc"] if provenance else "N/A"}
- Evidence records processed: {counts["evidence"]}
- Source records: {counts["sources"]}
- Claim records: {counts["claims"]}
- Contradiction records: {counts["contradictions"]}
- Framework schema valid: {schema["valid_records"]}
- Framework schema invalid: {schema["invalid_records"]}
- Traceability issues: {integration["traceability"]["issue_count"]}
- Records requiring human review: {review_count}
- Exceptions exported: {len(exceptions)}

## Record classification

{chr(10).join(f"- {key}: {value}" for key, value in sorted(classifications.items()))}

- Synthetic/test records identified: {synthetic_count}

## Interpretation and restrictions

Schema validity indicates conformance to the evidence-framework data structure only. It does not establish scientific validity, clinical efficacy, safety, biosimilarity, therapeutic equivalence, or regulatory approval.

Source-backed literature requires original-source verification and human review. Methodology records are for methodology context only. Negative test fixtures must never be treated as accepted evidence. Synthetic records, if present, are for software testing only.

EV-008 is an intentional negative test fixture representing an unsupported therapeutic claim. It must not be represented as accepted evidence.

The current dataset is literature-focused. Domain validators perform documentation-completeness checks only. No experimental biosimilarity or formulation/stability conclusion is made.

## Evidence routing

- Scientific literature records: {routing["scientific_literature_records"]}
- Methodology records: {routing["methodology_records"]}
- Negative test fixtures: {routing["negative_test_fixture_records"]}
- Unclassified non-domain records: {routing["unclassified_non_domain_records"]}
- Records outside experimental biosimilarity/formulation-stability domains (literature, methodology, and test fixtures): {routing["non_domain_records"]}
- Biosimilarity records: {routing["biosimilarity_records"]}
- Formulation/stability records: {routing["formulation_stability_records"]}

## Integration gaps

- QC-compatible records: {qc.get("compatible_records", "Not reported")}
- Technical QC-readiness flags (includes negative test fixtures): {qc.get("records_requiring_review", "Not reported")}
- Scientific/source human-review queue: {review_count}
- Negative test fixtures excluded from scientific review: {classifications.get("NEGATIVE_TEST_FIXTURE", 0)}
- Experimental QC field completeness is not established by this literature-focused dataset.
- No experimental biosimilarity or formulation/stability assessment is delivered.
- No automated contradiction resolution is performed.
- No AI/ML predictions, model training dataset, or model endpoint are delivered.

## Input and output contract

Inputs:
- evidence_framework/evidence_map.csv: evidence records and evidence identifiers.
- evidence_framework/source_register.csv: source metadata linked by source_id.
- Existing integration validation and traceability results.

Outputs:
- day3_qc_results.json: integration results and Day 3 delivery metadata.
- day3_exceptions.csv: schema and traceability exceptions.
- day3_provenance.csv: evidence/source mapping, classification, review status,
  usage restrictions, and processing timestamp.
- DAY_3_QC_REPORT.md: processing summary and limitations.
- DAY_3_HANDOVER_FOR_AMAN.md: handover, integration gaps, and next actions.

## Review controls

- Original evidence and source registers are read-only inputs.
- Original identifiers and source metadata are retained.
- Contradictions are listed, not automatically resolved.
- No record is declared scientifically approved by this delivery.
- Human review remains mandatory where flagged.

## Output files

- `day3_output/day3_qc_results.json`
- `day3_output/day3_exceptions.csv`
- `day3_output/day3_provenance.csv`
- `day3_output/DAY_3_QC_REPORT.md`
- `day3_output/DAY_3_HANDOVER_FOR_AMAN.md`
"""


def build_handover(integration, exceptions, provenance):
    classifications = {}
    for row in provenance:
        key = row["record_classification"]
        classifications[key] = classifications.get(key, 0) + 1

    review_count = sum(
        row["human_review_status"] == "REQUIRES_HUMAN_REVIEW"
        for row in provenance
    )

    return f"""# Day 3 Handover — Pharmaceutical Evidence QC

## Delivered

- QC results JSON generated from the existing integration workflow.
- Exception register containing schema and traceability findings.
- Provenance export linking evidence IDs to source metadata.
- Record classifications, human-review status, usage restrictions,
  and processing timestamps.
- QC summary report and this handover note.

## Current run

- Evidence records: {integration["record_counts"]["evidence"]}
- Sources: {integration["record_counts"]["sources"]}
- Schema-valid records: {integration["framework_schema_validation"]["valid_records"]}
- Schema-invalid records: {integration["framework_schema_validation"]["invalid_records"]}
- Traceability issues: {integration["traceability"]["issue_count"]}
- Exceptions exported: {len(exceptions)}
- Records requiring human review: {review_count}

## Record classification

{chr(10).join(f"- {key}: {value}" for key, value in sorted(classifications.items()))}

## Input contract

- Evidence input: `evidence_framework/evidence_map.csv`.
- Source input: `evidence_framework/source_register.csv`.
- Evidence-to-source linkage uses existing evidence_id and source_id values.
- Original source and evidence files must not be modified by this delivery script.

## Output contract

- `day3_qc_results.json`: integration findings and delivery metadata.
- `day3_exceptions.csv`: schema and traceability exceptions.
- `day3_provenance.csv`: record-level source details, classification,
  review status, restrictions, and UTC processing timestamp.
- `DAY_3_QC_REPORT.md`: QC summary and limitations.

## Integration gaps for Aman and AI/ML team

1. All source-backed records in the scientific/source review queue must receive human review. Technical readiness flags are reported separately and include negative test fixtures.
2. The current dataset is literature-focused, not an experimental QC dataset.
3. Experimental QC fields and their accepted formats must be agreed before
   connecting experimental formulation or biosimilarity records.
4. The AI/ML team must define its required input fields, output schema,
   missing-value handling, and model/version metadata before integration.
5. No AI/ML prediction or model-readiness claim is included in this delivery.
6. Contradictions require source-level assessment; they are not automatically
   resolved by this script.

## Required next actions and sign-off

1. Aman: review every exception and confirm EV-008 remains a negative test fixture.
2. Evidence owner: verify source titles, identifiers, publication details,
   and access information against original publications.
3. Domain reviewer: review the evidence interpretation and contradiction register.
4. AI/ML team: provide a documented input/output contract for the next integration.
5. Project owner: approve the reviewed records and document sign-off before
   downstream research use.

No record is scientifically approved by this automated delivery.

## Limitations

This package performs structural validation, traceability checks, provenance
export, and documentation-readiness review. It does not perform independent
literature appraisal, clinical assessment, experimental QC, or regulatory
evaluation. It does not establish efficacy, safety, biosimilarity, equivalence,
or approval.

## Reproduction

From the repository root:

`python day3_qc_delivery.py`

Run automated tests:

`python -m pytest -q`
"""


def run_day3(output_dir=None):
    output_dir = Path(output_dir) if output_dir is not None else OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    integration = run_integration()
    evidence = load_csv(EVIDENCE_FILE)
    sources = load_csv(SOURCE_FILE)

    exceptions = build_exceptions(integration)
    review_map = build_review_map(integration)
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    provenance = build_provenance(
        evidence,
        sources,
        processing_timestamp_utc=timestamp,
        review_by_id=review_map,
    )

    classifications = {}
    for row in provenance:
        key = row["record_classification"]
        classifications[key] = classifications.get(key, 0) + 1

    results = dict(integration)
    results["day3_delivery_metadata"] = {
        "processing_timestamp_utc": timestamp,
        "record_classification_counts": classifications,
        "synthetic_test_record_count": classifications.get(
            "SYNTHETIC_TEST_RECORD", 0
        ),
        "human_review_required_count": sum(
            row["human_review_status"] == "REQUIRES_HUMAN_REVIEW"
            for row in provenance
        ),
    }

    (output_dir / "day3_qc_results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    write_csv(
        output_dir / "day3_exceptions.csv",
        exceptions,
        [
            "exception_type", "record_id", "source_id",
            "severity", "details", "handling",
        ],
    )

    write_csv(
        output_dir / "day3_provenance.csv",
        provenance,
        [
            "evidence_id", "source_id", "concept", "evidence_category",
            "record_classification", "human_review_status",
            "usage_restrictions", "processing_timestamp_utc",
            "source_title", "authors_or_organization", "publication_year",
            "source_type", "url_or_identifier", "access_date", "version",
            "evidence_provenance_note", "source_provenance_note",
        ],
    )

    (output_dir / "DAY_3_QC_REPORT.md").write_text(
        build_report(integration, exceptions, provenance),
        encoding="utf-8",
    )

    (output_dir / "DAY_3_HANDOVER_FOR_AMAN.md").write_text(
        build_handover(integration, exceptions, provenance),
        encoding="utf-8",
    )

    print("Day 3 delivery generated.")
    print("Evidence:", len(provenance))
    print("Classifications:", classifications)
    print("Human review required:", results["day3_delivery_metadata"]["human_review_required_count"])
    print("Exceptions:", len(exceptions))
    print("Output folder:", output_dir)


if __name__ == "__main__":
    run_day3()
