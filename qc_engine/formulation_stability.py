"""Documentation-completeness checks for formulation and stability evidence.

These checks do not establish product quality, safety, efficacy, or stability.
All scientific conclusions require qualified human review.
"""

REQUIREMENTS = {
    "FORMULATION": [
        "candidate_product",
        "dosage_form",
        "composition",
        "manufacturing_method",
        "critical_quality_attributes",
        "test_methods",
        "results_summary",
        "acceptance_criteria",
        "source_reference",
        "limitations",
    ],
    "STABILITY": [
        "candidate_product",
        "batch_id",
        "storage_conditions",
        "study_duration",
        "sampling_points",
        "stability_indicating_methods",
        "attributes_monitored",
        "results_summary",
        "acceptance_criteria",
        "source_reference",
        "limitations",
    ],
}


def _missing(value):
    return value is None or value == "" or value == [] or value == {}


def assess_formulation_stability_record(record):
    """Check documentation completeness for one formulation/stability record."""
    if not isinstance(record, dict):
        return {
            "valid_record": False,
            "documentation_complete": False,
            "missing_fields": [],
            "errors": ["Record must be a dictionary."],
            "review_required": True,
            "review_status": "INVALID_RECORD",
            "scientific_conclusion": None,
        }

    category = str(record.get("evidence_category", "")).strip().upper()

    if category not in REQUIREMENTS:
        return {
            "evidence_id": record.get("evidence_id"),
            "evidence_category": category,
            "valid_record": False,
            "documentation_complete": False,
            "missing_fields": [],
            "errors": ["evidence_category must be FORMULATION or STABILITY."],
            "review_required": True,
            "review_status": "INVALID_CATEGORY",
            "scientific_conclusion": None,
        }

    required_fields = ["evidence_id", *REQUIREMENTS[category]]
    missing_fields = [
        field for field in required_fields
        if field not in record or _missing(record[field])
    ]

    complete = not missing_fields

    return {
        "evidence_id": record.get("evidence_id"),
        "evidence_category": category,
        "valid_record": True,
        "documentation_complete": complete,
        "missing_fields": missing_fields,
        "errors": [],
        "review_required": True,
        "review_status": (
            "READY_FOR_HUMAN_REVIEW" if complete
            else "INCOMPLETE"
        ),
        "scientific_conclusion": None,
        "quality_or_stability_determined": False,
    }


def assess_formulation_stability_dataset(records):
    """Assess a list of formulation and stability evidence records."""
    if not isinstance(records, list):
        raise TypeError("records must be a list.")

    results = [
        assess_formulation_stability_record(record)
        for record in records
    ]

    return {
        "record_count": len(results),
        "complete_count": sum(
            result["documentation_complete"] for result in results
        ),
        "incomplete_count": sum(
            not result["documentation_complete"] for result in results
        ),
        "human_review_required_count": len(results),
        "scientific_conclusion": None,
        "quality_or_stability_determined": False,
        "results": results,
    }
