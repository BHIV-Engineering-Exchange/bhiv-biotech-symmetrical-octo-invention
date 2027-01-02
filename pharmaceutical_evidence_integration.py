import csv
import json
from pathlib import Path
from collections import Counter

from jsonschema import Draft202012Validator

from qc_engine.biosimilarity import (
    EVIDENCE_REQUIREMENTS,
    assess_biosimilarity_dataset,
)
from qc_engine.formulation_stability import (
    REQUIREMENTS as FORMULATION_STABILITY_REQUIREMENTS,
    assess_formulation_stability_dataset,
)



ROOT = Path(__file__).resolve().parent
FRAMEWORK_DIR = ROOT / "evidence_framework"

EVIDENCE_FILE = FRAMEWORK_DIR / "evidence_map.csv"
SOURCE_FILE = FRAMEWORK_DIR / "source_register.csv"
CLAIM_FILE = FRAMEWORK_DIR / "claim_traceability.csv"
CONTRADICTION_FILE = FRAMEWORK_DIR / "contradiction_register.csv"
FRAMEWORK_SCHEMA_FILE = FRAMEWORK_DIR / "evidence_schema.json"

FRAMEWORK_VERSION = "1.0"

# These fields are required by the existing QC Engine schema.
QC_REQUIRED_FIELDS = [
    "schema_version",
    "evidence_id",
    "study_id",
    "source",
    "protocol_reference",
    "sample_identification",
    "control_identification",
    "experimental_conditions",
    "measurement_method",
    "method_validation_status",
    "raw_data_availability",
    "missing_data",
    "deviations",
    "statistical_reporting",
    "reproducibility",
    "limitations",
    "evidence_category",
    "synthetic_data_declaration",
    "reviewer_status",
    "evidence_quality",
    "final_review_status",
]

# Presence checks only. These are not scientific acceptance limits.
FORMULATION_FIELDS = [
    "dosage_form",
    "composition",
    "strength",
    "excipients",
    "manufacturing_process",
    "characterization_method",
    "acceptance_criteria",
]

STABILITY_FIELDS = [
    "product_name",
    "batch_id",
    "storage_condition",
    "time_point",
    "test_parameter",
    "test_method",
    "result",
    "acceptance_criteria",
]


def load_csv(path):
    """Load a CSV file using UTF-8 and return its records."""
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_json(path):
    """Load a JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_framework_records(evidence_records, source_records):
    """Validate framework evidence against its own JSON Schema."""

    schema = load_json(FRAMEWORK_SCHEMA_FILE)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    source_lookup = {
        record["source_id"]: record
        for record in source_records
    }

    results = []

    for evidence in evidence_records:
        source = source_lookup.get(evidence.get("source_id"))

        record = {
            "evidence_id": evidence.get("evidence_id"),
            "source_id": evidence.get("source_id"),
            "concept": evidence.get("concept"),
            "evidence_category": evidence.get("evidence_category"),
            "study_design": evidence.get("study_design") or None,
            "population_or_model": evidence.get("population_or_model") or None,
            "intervention_or_exposure": evidence.get("intervention_or_exposure") or None,
            "comparator": evidence.get("comparator") or None,
            "outcome": evidence.get("outcome") or None,
            "main_finding": evidence.get("main_finding") or None,
            "evidence_strength": evidence.get("evidence_strength"),
            "limitations": [
                item.strip()
                for item in (evidence.get("limitations") or "").split(";")
                if item.strip()
            ],
            "contradiction_status": evidence.get("contradiction_status"),
            "provenance": {
                "source_title": source.get("title", "") if source else "",
                "source_type": source.get("source_type", "") if source else "",
                "source_identifier": (
                    source.get("url_or_identifier", "") if source else ""
                ),
                "access_date": source.get("access_date", "") if source else "",
                "version": source.get("version", "") if source else "",
                "provenance_note": evidence.get("provenance_note", ""),
            },
            "version": FRAMEWORK_VERSION,
        }

        errors = sorted(
            validator.iter_errors(record),
            key=lambda error: str(error.path),
        )

        results.append({
            "evidence_id": evidence.get("evidence_id"),
            "source_id": evidence.get("source_id"),
            "valid": not errors,
            "errors": [
                f"{'.'.join(str(part) for part in error.path) or '<record>'}: "
                f"{error.message}"
                for error in errors
            ],
        })

    return results


def validate_traceability(evidence_records, source_records,
                          claim_records, contradiction_records):
    """Check evidence, source, claim and contradiction relationships."""

    evidence_ids = {r["evidence_id"] for r in evidence_records}
    source_ids = {r["source_id"] for r in source_records}
    claim_ids = {r["claim_id"] for r in claim_records}

    issues = []

    for evidence in evidence_records:
        if evidence["source_id"] not in source_ids:
            issues.append({
                "type": "MISSING_SOURCE",
                "record_id": evidence["evidence_id"],
                "reference": evidence["source_id"],
            })

    for claim in claim_records:
        if claim["evidence_id"] not in evidence_ids:
            issues.append({
                "type": "MISSING_EVIDENCE_FOR_CLAIM",
                "record_id": claim["claim_id"],
                "reference": claim["evidence_id"],
            })

        if claim["source_id"] not in source_ids:
            issues.append({
                "type": "MISSING_SOURCE_FOR_CLAIM",
                "record_id": claim["claim_id"],
                "reference": claim["source_id"],
            })

    for contradiction in contradiction_records:
        if contradiction["claim_id"] not in claim_ids:
            issues.append({
                "type": "MISSING_CLAIM_FOR_CONTRADICTION",
                "record_id": contradiction["contradiction_id"],
                "reference": contradiction["claim_id"],
            })

        for field in ("evidence_id_a", "evidence_id_b"):
            if contradiction[field] not in evidence_ids:
                issues.append({
                    "type": "MISSING_EVIDENCE_FOR_CONTRADICTION",
                    "record_id": contradiction["contradiction_id"],
                    "reference": contradiction[field],
                })

        for field in ("source_id_a", "source_id_b"):
            if contradiction[field] not in source_ids:
                issues.append({
                    "type": "MISSING_SOURCE_FOR_CONTRADICTION",
                    "record_id": contradiction["contradiction_id"],
                    "reference": contradiction[field],
                })

    return issues


def assess_qc_compatibility(evidence_records):
    """
    Identify information missing for the existing QC Engine schema.

    This does not invent missing experimental details or submit
    framework records as if they were complete QC records.
    """

    results = []

    for evidence in evidence_records:
        available = {
            "evidence_id": evidence.get("evidence_id"),
            "source": evidence.get("source_id"),
            "limitations": evidence.get("limitations"),
            "evidence_category": evidence.get("evidence_category"),
        }

        missing = [
            field for field in QC_REQUIRED_FIELDS
            if not available.get(field)
        ]

        results.append({
            "evidence_id": evidence.get("evidence_id"),
            "qc_engine_compatible": len(missing) == 0,
            "missing_qc_fields": missing,
            "review_required": bool(missing),
        })

    return results


def check_domain_record(record, required_fields, domain):
    """
    Check whether required domain metadata is present.

    This checks completeness only. It does not evaluate scientific
    suitability or invent acceptance criteria.
    """

    missing = [
        field
        for field in required_fields
        if record.get(field) is None
        or str(record.get(field)).strip() == ""
    ]

    return {
        "domain": domain,
        "record_id": record.get("record_id"),
        "complete": not missing,
        "missing_fields": missing,
        "review_required": bool(missing),
        "scientific_acceptance_assessed": False,
    }


def check_formulation_record(record):
    """Check formulation metadata completeness."""
    return check_domain_record(
        record,
        FORMULATION_FIELDS,
        "FORMULATION",
    )


def check_stability_record(record):
    """Check stability metadata completeness."""
    return check_domain_record(
        record,
        STABILITY_FIELDS,
        "STABILITY",
    )


def run_integration():
    """Run the complete pharmaceutical evidence integration."""

    evidence = load_csv(EVIDENCE_FILE)
    sources = load_csv(SOURCE_FILE)
    claims = load_csv(CLAIM_FILE)
    contradictions = load_csv(CONTRADICTION_FILE)

    schema_results = validate_framework_records(evidence, sources)

    traceability_issues = validate_traceability(
        evidence,
        sources,
        claims,
        contradictions,
    )

    qc_results = assess_qc_compatibility(evidence)

    biosimilarity_categories = set(EVIDENCE_REQUIREMENTS)
    formulation_stability_categories = set(
        FORMULATION_STABILITY_REQUIREMENTS
    )

    biosimilarity_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        in biosimilarity_categories
    ]

    formulation_stability_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        in formulation_stability_categories
    ]

    domain_categories = (
        biosimilarity_categories | formulation_stability_categories
    )

    scientific_literature_categories = {
        "TRADITIONAL_KNOWLEDGE",
        "SYSTEMATIC_REVIEW",
        "META_ANALYSIS",
    }

    methodology_categories = {"METHODOLOGY"}
    negative_test_categories = {"UNSUPPORTED_CLAIM"}

    scientific_literature_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        in scientific_literature_categories
    ]

    methodology_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        in methodology_categories
    ]

    negative_test_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        in negative_test_categories
    ]

    non_domain_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        not in domain_categories
    ]

    classified_non_domain_count = (
        len(scientific_literature_records)
        + len(methodology_records)
        + len(negative_test_records)
    )


    # Exclude negative test fixtures from scientific human review.
    human_review_records = [
        record for record in evidence
        if str(record.get("evidence_category", "")).strip().upper()
        not in negative_test_categories
    ]

    biosimilarity_results = assess_biosimilarity_dataset(
        biosimilarity_records
    )

    formulation_stability_results = (
        assess_formulation_stability_dataset(
            formulation_stability_records
        )
    )

    output = {
        "integration": "BHIV Pharmaceutical Evidence Quality Integration",
        "version": "1.1.0",
        "purpose": "Evidence traceability and domain-specific documentation quality review",
        "scientific_conclusion": None,

        "record_counts": {
            "evidence": len(evidence),
            "sources": len(sources),
            "claims": len(claims),
            "contradictions": len(contradictions),
        },

        "framework_schema_validation": {
            "valid_records": sum(
                1 for record in schema_results if record["valid"]
            ),
            "invalid_records": sum(
                1 for record in schema_results if not record["valid"]
            ),
            "results": schema_results,
        },

        "traceability": {
            "issue_count": len(traceability_issues),
            "issues": traceability_issues,
        },

        "scientific_human_review": {
            "human_review_required_count": len(human_review_records),
            "excluded_negative_test_fixture_count": len(negative_test_records),
            "excluded_evidence_ids": [
                record.get("evidence_id")
                for record in negative_test_records
            ],
        },

        "qc_engine_compatibility": {
            "compatible_records": sum(
                1 for record in qc_results
                if record["qc_engine_compatible"]
            ),
            "records_requiring_review": sum(
                1 for record in qc_results
                if record["review_required"]
            ),
            "scope": (
                "Readiness check only. Literature framework records "
                "are not automatically treated as experimental QC records."
            ),
            "results": qc_results,
        },

        "biosimilarity_validation": biosimilarity_results,

        "formulation_stability_validation": (
            formulation_stability_results
        ),
        "evidence_routing": {
            "literature_records": len(scientific_literature_records),
            "literature_only_records": len(scientific_literature_records),
            "scientific_literature_records": len(
                scientific_literature_records
            ),
            "methodology_records": len(methodology_records),
            "negative_test_fixture_records": len(negative_test_records),
            "unclassified_non_domain_records": (
                len(non_domain_records) - classified_non_domain_count
            ),
            "non_domain_records": len(non_domain_records),
            "non_domain_records_scope": (
                "Records outside experimental biosimilarity/formulation-stability "
                "domains; includes scientific literature, methodology, and "
                "negative test fixtures."
            ),
            "biosimilarity_records": len(biosimilarity_records),
            "formulation_stability_records": len(
                formulation_stability_records
            ),
        },

        "domain_rule_scope": {
            "biosimilarity": "Documentation completeness only",
            "formulation": "Documentation completeness only",
            "stability": "Documentation completeness only",
            "acceptance_limits_invented": False,
            "scientific_conclusions_automated": False,
        },

        "data_integrity": {
            "original_ids_preserved": True,
            "source_provenance_preserved": True,
            "contradictions_automatically_resolved": False,
        },
    }

    return output


def main():
    output = run_integration()

    output_path = ROOT / "pharmaceutical_evidence_integration_output.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(output, file, indent=2, ensure_ascii=False)

    print("Pharmaceutical Evidence Integration complete.")
    print("Evidence records:", output["record_counts"]["evidence"])
    print("Source records:", output["record_counts"]["sources"])
    print("Claim records:", output["record_counts"]["claims"])
    print("Contradiction records:", output["record_counts"]["contradictions"])

    print(
        "Framework schema valid:",
        output["framework_schema_validation"]["valid_records"],
    )
    print(
        "Framework schema invalid:",
        output["framework_schema_validation"]["invalid_records"],
    )
    print(
        "Traceability issues:",
        output["traceability"]["issue_count"],
    )
    print(
        "QC records requiring review:",
        output["qc_engine_compatibility"]["records_requiring_review"],
    )
    print("Output:", output_path.name)
    print("Scientific conclusion: None")


if __name__ == "__main__":
    main()
