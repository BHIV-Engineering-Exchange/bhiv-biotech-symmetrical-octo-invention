import pytest

from qc_engine.biosimilarity import (
    assess_biosimilarity_record,
    assess_biosimilarity_dataset,
)


def make_record(category="ANALYTICAL"):
    record = {
        "evidence_id": "TEST-001",
        "evidence_category": category,
        "candidate_product": "Candidate A",
        "reference_product": "Reference A",
        "source_reference": "TEST-SOURCE-001",
        "study_design": "Synthetic test study",
        "method_or_assay": "Synthetic test method",
        "measured_attributes": ["Attribute A"],
        "results_summary": "Synthetic test result",
        "limitations": "Synthetic test limitation",
    }

    category_fields = {
        "ANALYTICAL": {"quality_attributes": ["Purity"]},
        "STRUCTURAL": {"structural_attributes": ["Structure"]},
        "FUNCTIONAL": {"functional_assay": "Test assay"},
        "PK": {"pk_parameters": ["AUC"]},
        "PD": {"pd_parameters": ["Test parameter"]},
        "IMMUNOGENICITY": {
            "immunogenicity_assessment": "Test assessment"
        },
        "PRECLINICAL": {
            "model": "Test model",
            "endpoints": ["Test endpoint"],
        },
        "CLINICAL": {
            "population": "Test population",
            "endpoints": ["Test endpoint"],
        },
    }

    record.update(category_fields[category])
    return record


@pytest.mark.parametrize(
    "category",
    [
        "ANALYTICAL",
        "STRUCTURAL",
        "FUNCTIONAL",
        "PK",
        "PD",
        "IMMUNOGENICITY",
        "PRECLINICAL",
        "CLINICAL",
    ],
)
def test_complete_evidence_categories(category):
    result = assess_biosimilarity_record(make_record(category))
    assert result["documentation_complete"] is True
    assert result["missing_fields"] == []


def test_missing_required_field():
    record = make_record()
    del record["quality_attributes"]

    result = assess_biosimilarity_record(record)
    assert result["documentation_complete"] is False
    assert "quality_attributes" in result["missing_fields"]


def test_unsupported_category():
    record = make_record()
    record["evidence_category"] = "UNSUPPORTED"

    result = assess_biosimilarity_record(record)
    assert result["valid_record"] is False


def test_non_dictionary_record():
    result = assess_biosimilarity_record("invalid")
    assert result["valid_record"] is False
    assert result["review_required"] is True


def test_dataset_summary():
    records = [
        make_record("ANALYTICAL"),
        {"evidence_id": "TEST-002"},
    ]

    result = assess_biosimilarity_dataset(records)

    assert result["record_count"] == 2
    assert result["complete_records"] == 1
    assert result["incomplete_records"] == 1


def test_dataset_requires_list():
    with pytest.raises(TypeError):
        assess_biosimilarity_dataset({})
