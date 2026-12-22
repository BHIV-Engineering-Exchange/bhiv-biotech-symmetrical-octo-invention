import pytest

from qc_engine.formulation_stability import (
    assess_formulation_stability_record,
    assess_formulation_stability_dataset,
)


def make_record(category):
    common = {
        "evidence_id": "FS-001",
        "evidence_category": category,
        "candidate_product": "Synthetic test product",
        "source_reference": "Synthetic test source",
        "results_summary": "Synthetic test results",
        "acceptance_criteria": "Criteria documented for testing",
        "limitations": "Synthetic test only",
    }

    if category == "FORMULATION":
        common.update({
            "dosage_form": "Tablet",
            "composition": ["Ingredient A"],
            "manufacturing_method": "Documented method",
            "critical_quality_attributes": ["Appearance"],
            "test_methods": ["Documented test"],
        })
    else:
        common.update({
            "batch_id": "BATCH-001",
            "storage_conditions": "Documented conditions",
            "study_duration": "Documented duration",
            "sampling_points": ["Initial", "Final"],
            "stability_indicating_methods": ["Documented method"],
            "attributes_monitored": ["Appearance"],
        })

    return common


@pytest.mark.parametrize("category", ["FORMULATION", "STABILITY"])
def test_complete_record_is_ready_for_human_review(category):
    result = assess_formulation_stability_record(make_record(category))
    assert result["valid_record"] is True
    assert result["documentation_complete"] is True
    assert result["review_status"] == "READY_FOR_HUMAN_REVIEW"
    assert result["scientific_conclusion"] is None


@pytest.mark.parametrize("category", ["FORMULATION", "STABILITY"])
def test_missing_field_is_reported(category):
    record = make_record(category)
    del record["source_reference"]

    result = assess_formulation_stability_record(record)

    assert result["documentation_complete"] is False
    assert "source_reference" in result["missing_fields"]
    assert result["review_status"] == "INCOMPLETE"


def test_unsupported_category_is_rejected():
    result = assess_formulation_stability_record({
        "evidence_id": "FS-002",
        "evidence_category": "OTHER",
    })
    assert result["valid_record"] is False
    assert result["review_status"] == "INVALID_CATEGORY"


def test_non_dictionary_record_is_rejected():
    result = assess_formulation_stability_record("invalid")
    assert result["valid_record"] is False


def test_dataset_summary():
    records = [
        make_record("FORMULATION"),
        make_record("STABILITY"),
        {"evidence_id": "FS-003", "evidence_category": "FORMULATION"},
    ]

    result = assess_formulation_stability_dataset(records)

    assert result["record_count"] == 3
    assert result["complete_count"] == 2
    assert result["incomplete_count"] == 1
    assert result["human_review_required_count"] == 3


def test_dataset_requires_list():
    with pytest.raises(TypeError):
        assess_formulation_stability_dataset({})
