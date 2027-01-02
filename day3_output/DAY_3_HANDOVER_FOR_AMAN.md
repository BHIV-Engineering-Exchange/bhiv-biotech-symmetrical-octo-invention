# Day 3 Handover — Pharmaceutical Evidence QC

## Delivered

- QC results JSON generated from the existing integration workflow.
- Exception register containing schema and traceability findings.
- Provenance export linking evidence IDs to source metadata.
- Record classifications, human-review status, usage restrictions,
  and processing timestamps.
- QC summary report and this handover note.

## Current run

- Evidence records: 9
- Sources: 8
- Schema-valid records: 8
- Schema-invalid records: 1
- Traceability issues: 0
- Exceptions exported: 1
- Records requiring human review: 8

## Record classification

- NEGATIVE_TEST_FIXTURE: 1
- SOURCE_BACKED_LITERATURE: 7
- SOURCE_BACKED_METHODOLOGY: 1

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
