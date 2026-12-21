# BHIV AYUSHMAN – Day 1 Task Report
## Pharmaceutical Evidence Quality

**Assigned to:** Shyamal Jadhav  
**Task:** Inventory evidence categories, sources, record fields and current QC rules.

---

## 1. Research Scope Sheet

### Research objectives
- Understand the existing pharmaceutical evidence framework.
- Identify available evidence categories and sources.
- Understand the existing QC Engine.
- Identify available data and its structure.
- Identify gaps in quality checking and evidence traceability.

### Priority research areas
1. Analytical evidence
2. Structural evidence
3. Functional evidence
4. Pharmacokinetic evidence
5. Pharmacodynamic evidence
6. Immunogenicity evidence
7. Preclinical evidence
8. Clinical evidence
9. Traditional knowledge and other research evidence in the separate evidence framework.

### Scope limitations
The system organizes and evaluates evidence records. It does not independently establish:
- Clinical efficacy.
- Product safety.
- Biosimilarity or equivalence.
- Regulatory approval.
- Manufacturing suitability.

---

## 2. Data and Source Inventory

### A. Pharmaceutical Evidence Framework

| Resource | Available records |
|---|---:|
| Source register | 7 |
| Evidence map | 8 |
| Claim traceability | 8 |
| Contradiction register | 3 |

Research subject: Turmeric and curcumin.

Identified source organizations include:
- NIH / NCCIH
- PubMed-indexed journals
- Cochrane

The source register contains publication information, identifiers, publication years, authority levels, relevance and provenance notes.

### B. Evidence Data Fields

Important fields include:
- source_id
- evidence_id
- claim_id
- evidence_category
- study_design
- population_or_model
- intervention_or_exposure
- comparator
- outcome
- main_finding
- evidence_strength
- limitations
- contradiction_status
- provenance_note

### C. QC Engine Data

| Resource | Details |
|---|---|
| JSON Schema | evidence_qc_schema_v1.0.0.json |
| Schema version | 1.0.0 |
| Synthetic JSON dataset | synthetic_evidence.json |
| CSV dataset | candidate_evidence.csv |
| CSV records inspected | 10 |
| CSV columns | 12 |
| Data declaration | Synthetic software-testing data |

The QC Engine schema defines eight evidence categories and 21 required fields.

The inspected CSV contains seven categories: Analytical, Structural, Functional, Pharmacokinetic, Pharmacodynamic, Immunogenicity and Preclinical.

---

## 3. Existing QC Rules and Gap Inventory

| QC rule | Existing function | Status |
|---|---|---|
| JSON Schema validation | validate_record() | Implemented |
| Required-field validation | validate_record() | Implemented |
| Completeness checking | completeness() | Implemented |
| Duplicate evidence detection | detect_duplicates() | Implemented |
| Duplicate study detection | detect_duplicates() | Implemented |
| Conflict detection | detect_conflicts() | Implemented |
| Evidence quality classification | classify_record() | Implemented |
| Human-review requirement | human_review_required() | Implemented |
| Dataset processing | process_dataset() | Implemented |
| Candidate/reference comparison | compare_candidate_reference() | Function present |

### Identified gaps

1. Dedicated formulation QC rules are not demonstrated.
2. Dedicated stability QC rules are not demonstrated.
3. Integration between the evidence framework and QC Engine remains to be demonstrated.
4. CSV category mapping requires verification because Pharmacokinetic/Pharmacodynamic differ from PK/PD in the QC schema.
5. Original research publications require appropriate source verification.
6. Automated QC does not establish scientific truth or clinical conclusions.

---

## 4. Existing Workflow Map

### Pharmaceutical Evidence Framework

Scientific Sources  
↓  
Source Register  
↓  
Evidence Map  
↓  
Claim Traceability  
↓  
Contradiction Register  
↓  
Evidence Limitations and Research Gaps  
↓  
Human Review

### QC Engine

Evidence JSON Dataset  
↓  
JSON Schema Validation  
↓  
Completeness Checking  
↓  
Duplicate Detection  
↓  
Conflict Detection  
↓  
Evidence Quality Classification  
↓  
Human Review Assessment  
↓  
QC Report Generation  
↓  
JSON Output

The integration of these two workflows remains a future development requirement.

---

## 5. Baseline Test Results

### Test environment

Python version: 3.10.11  
Virtual environment: .venv310

### Test command

python -m pytest -q

### Result

39 passed

All 39 tests passed in the Python 3.10.11 environment.

### Additional observation

Testing through the separate Python 3.14.7 `.venv` environment resulted in:

- 35 passed
- 4 failed

The failures concerned packaged resource imports (`qc_engine.schemas` and `qc_engine.data`). The Python 3.10.11 environment had the editable package installation and passed all tests.

---

## Day 1 Conclusion

The existing project contains a pharmaceutical evidence-mapping framework and a separate QC Engine.

The evidence framework organizes sources, evidence records, scientific claims and contradictions.

The QC Engine performs structural validation, completeness checking, duplicate detection, conflict detection, quality classification and human-review assessment.

The baseline test suite passes all 39 tests under Python 3.10.11.

The major future requirement is to establish reliable integration between both systems while preserving source traceability, evidence limitations, synthetic/real declarations and human-review requirements.

**Day 1 objective: Inventory existing evidence categories, sources, record fields, current QC rules and implementation gaps.**