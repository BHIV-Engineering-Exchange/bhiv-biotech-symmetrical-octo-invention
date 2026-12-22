"""Create Day 3 QC, exception, provenance, and handover outputs.

Run from the repository root:
    python day3_qc_delivery.py
"""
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
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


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
            "handling": "Investigate against the source registers; do not infer a link.",
        })
    return exceptions


def build_provenance(evidence, sources):
    source_by_id = {row["source_id"]: row for row in sources}
    rows = []
    for item in evidence:
        source = source_by_id.get(item.get("source_id"), {})
        rows.append({
            "evidence_id": item.get("evidence_id", ""),
            "source_id": item.get("source_id", ""),
            "concept": item.get("concept", ""),
            "evidence_category": item.get("evidence_category", ""),
            "source_title": source.get("title", ""),
            "authors_or_organization": source.get("authors_or_organization", ""),
            "publication_year": source.get("publication_year", ""),
            "source_type": source.get("source_type", ""),
            "url_or_identifier": source.get("url_or_identifier", ""),
            "access_date": source.get("access_date", ""),
            "version": source.get("version", ""),
            "evidence_provenance_note": item.get("provenance_note", ""),
            "source_provenance_note": source.get("provenance_note", ""),
        })
    return rows


def build_report(integration, exceptions, provenance_count):
    counts = integration["record_counts"]
    schema = integration["framework_schema_validation"]
    qc = integration["qc_engine_compatibility"]
    routing = integration["evidence_routing"]
    return f"""# Day 3 Pharmaceutical Evidence QC Report

## Processing summary

- Run timestamp (UTC): {datetime.now(timezone.utc).isoformat(timespec="seconds")}
- Evidence records processed: {counts["evidence"]}
- Source records: {counts["sources"]}
- Claim records: {counts["claims"]}
- Contradiction records: {counts["contradictions"]}
- Framework schema valid: {schema["valid_records"]}
- Framework schema invalid: {schema["invalid_records"]}
- Traceability issues: {integration["traceability"]["issue_count"]}
- Records requiring human review: {qc["records_requiring_review"]}
- Provenance rows exported: {provenance_count}
- Exceptions exported: {len(exceptions)}

## Interpretation

Schema validity indicates conformance to the evidence-framework data structure only. It does not establish scientific validity, clinical efficacy, safety, biosimilarity, therapeutic equivalence, or regulatory approval.

The invalid record EV-008 is an intentional negative test case representing an unsupported therapeutic claim. It is retained and reported as an exception; it must not be represented as accepted evidence.

The current dataset is literature-focused. Domain validators perform documentation-completeness checks only. No experimental biosimilarity or formulation/stability conclusion is made.

## Evidence routing

- Literature records: {routing["literature_records"]}
- Biosimilarity records: {routing["biosimilarity_records"]}
- Formulation/stability records: {routing["formulation_stability_records"]}

## Review controls

- Original evidence and source registers are read-only inputs to this delivery script.
- Source identifiers and evidence identifiers are retained.
- Contradictions are listed, not automatically resolved.
- All QC readiness results requiring review remain subject to human review.
- No acceptance limits or scientific conclusions are invented.

## Output files

- `day3_output/day3_qc_results.json`
- `day3_output/day3_exceptions.csv`
- `day3_output/day3_provenance.csv`
- `day3_output/DAY_3_QC_REPORT.md`
- `day3_output/DAY_3_HANDOVER_FOR_AMAN.md`
"""


def build_handover(integration, exceptions):
    return f"""# Day 3 Handover — Pharmaceutical Evidence QC

## Delivered
- QC results JSON generated from the existing integration workflow.
- Exception register containing schema and traceability findings.
- Provenance export linking evidence IDs to source-register metadata.
- QC summary report and this handover note.

## Current run
- Evidence records: {integration["record_counts"]["evidence"]}
- Sources: {integration["record_counts"]["sources"]}
- Schema-valid records: {integration["framework_schema_validation"]["valid_records"]}
- Schema-invalid records: {integration["framework_schema_validation"]["invalid_records"]}
- Traceability issues: {integration["traceability"]["issue_count"]}
- Exceptions exported: {len(exceptions)}

## Review required
1. Review each exception in `day3_exceptions.csv`.
2. Keep EV-008 classified as the intentional unsupported-claim negative test.
3. Review the contradiction register; do not resolve disagreements without source-level assessment.
4. Confirm source metadata and access details before using records in a formal research submission.

## Limitations
This package performs structural validation, traceability checks, provenance export, and documentation-readiness review. It does not perform independent literature appraisal, clinical assessment, experimental QC, or regulatory evaluation. It does not establish efficacy, safety, biosimilarity, equivalence, or approval.

## Reproduction
From the repository root, run:
`python day3_qc_delivery.py`

Run automated tests with:
`python -m pytest -q`
"""


def run_day3():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    integration = run_integration()
    evidence = load_csv(EVIDENCE_FILE)
    sources = load_csv(SOURCE_FILE)

    exceptions = build_exceptions(integration)
    provenance = build_provenance(evidence, sources)

    results_path = OUTPUT_DIR / "day3_qc_results.json"
    results_path.write_text(
        json.dumps(integration, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    write_csv(
        OUTPUT_DIR / "day3_exceptions.csv",
        exceptions,
        ["exception_type", "record_id", "source_id", "severity", "details", "handling"],
    )
    write_csv(
        OUTPUT_DIR / "day3_provenance.csv",
        provenance,
        [
            "evidence_id", "source_id", "concept", "evidence_category",
            "source_title", "authors_or_organization", "publication_year",
            "source_type", "url_or_identifier", "access_date", "version",
            "evidence_provenance_note", "source_provenance_note",
        ],
    )
    (OUTPUT_DIR / "DAY_3_QC_REPORT.md").write_text(
        build_report(integration, exceptions, len(provenance)), encoding="utf-8"
    )
    (OUTPUT_DIR / "DAY_3_HANDOVER_FOR_AMAN.md").write_text(
        build_handover(integration, exceptions), encoding="utf-8"
    )

    print("Day 3 delivery generated.")
    print("Evidence:", integration["record_counts"]["evidence"])
    print("Schema valid:", integration["framework_schema_validation"]["valid_records"])
    print("Schema invalid:", integration["framework_schema_validation"]["invalid_records"])
    print("Traceability issues:", integration["traceability"]["issue_count"])
    print("Exceptions:", len(exceptions))
    print("Provenance rows:", len(provenance))
    print("Output folder:", OUTPUT_DIR)


if __name__ == "__main__":
    run_day3()
