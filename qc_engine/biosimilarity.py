"""Documentation completeness checks for biosimilarity evidence.

This module supports evidence organization and human review.
It does not determine scientific equivalence or regulatory approval.
"""

from typing import Any


EVIDENCE_REQUIREMENTS = {
    "ANALYTICAL": ["quality_attributes"],
    "STRUCTURAL": ["structural_attributes"],
    "FUNCTIONAL": ["functional_assay"],
    "PK": ["pk_parameters"],
    "PD": ["pd_parameters"],
    "IMMUNOGENICITY": ["immunogenicity_assessment"],
    "PRECLINICAL": ["model", "endpoints"],
    "CLINICAL": ["population", "endpoints"],
}

BASE_REQUIRED_FIELDS = [
    "evidence_id",
    "evidence_category",
    "candidate_product",
    "reference_product",
    "source_reference",
    "study_design",
    "method_or_assay",
    "measured_attributes",
    "results_summary",
    "limitations",
]


def _is_missing(value: Any) -> bool:
    """Return True for missing or blank documentation."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def assess_biosimilarity_record(record: Any) -> dict:
    """Check documentation completeness for one evidence record."""

    if not isinstance(record, dict):
        return {
            "evidence_id": None,
            "valid_record": False,
            "documentation_complete": False,
            "missing_fields": [],
            "errors": ["Record must be a JSON object."],
            "review_required": True,
            "scientific_conclusion": None,
        }

    evidence_id = record.get("evidence_id")
    category = record.get("evidence_category")

    errors = []
    missing = []

    if not isinstance(category, str) or not category.strip():
        errors.append("Evidence category is missing.")
        category = ""
    else:
        category = category.strip().upper()

    if category and category not in EVIDENCE_REQUIREMENTS:
        errors.append(f"Unsupported evidence category: {category}")

    required_fields = BASE_REQUIRED_FIELDS.copy()

    if category in EVIDENCE_REQUIREMENTS:
        required_fields.extend(EVIDENCE_REQUIREMENTS[category])

    for field in required_fields:
        if _is_missing(record.get(field)):
            missing.append(field)

    complete = not missing and not errors

    return {
        "evidence_id": evidence_id,
        "evidence_category": category or None,
        "valid_record": not errors,
        "documentation_complete": complete,
        "missing_fields": missing,
        "errors": errors,
        "review_required": True,
        "review_status": (
            "READY_FOR_HUMAN_REVIEW" if complete else "INCOMPLETE"
        ),
        "scientific_conclusion": None,
        "biosimilarity_determined": False,
    }


def assess_biosimilarity_dataset(records: Any) -> dict:
    """Assess a collection of biosimilarity evidence records."""

    if not isinstance(records, list):
        raise TypeError("Records must be supplied as a list.")

    results = [
        assess_biosimilarity_record(record)
        for record in records
    ]

    return {
        "record_count": len(results),
        "complete_records": sum(
            1 for item in results
            if item["documentation_complete"]
        ),
        "incomplete_records": sum(
            1 for item in results
            if not item["documentation_complete"]
        ),
        "human_review_required": len(results),
        "scientific_conclusion": None,
        "biosimilarity_determined": False,
        "results": results,
    }
