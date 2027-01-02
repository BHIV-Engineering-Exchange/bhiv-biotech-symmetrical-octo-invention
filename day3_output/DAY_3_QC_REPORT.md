# Day 3 Pharmaceutical Evidence QC Report

## Processing summary

- Run timestamp (UTC): 2027-01-02T06:42:49+00:00
- Evidence records processed: 9
- Source records: 8
- Claim records: 9
- Contradiction records: 4
- Framework schema valid: 8
- Framework schema invalid: 1
- Traceability issues: 0
- Records requiring human review: 8
- Exceptions exported: 1

## Record classification

- NEGATIVE_TEST_FIXTURE: 1
- SOURCE_BACKED_LITERATURE: 7
- SOURCE_BACKED_METHODOLOGY: 1

- Synthetic/test records identified: 0

## Interpretation and restrictions

Schema validity indicates conformance to the evidence-framework data structure only. It does not establish scientific validity, clinical efficacy, safety, biosimilarity, therapeutic equivalence, or regulatory approval.

Source-backed literature requires original-source verification and human review. Methodology records are for methodology context only. Negative test fixtures must never be treated as accepted evidence. Synthetic records, if present, are for software testing only.

EV-008 is an intentional negative test fixture representing an unsupported therapeutic claim. It must not be represented as accepted evidence.

The current dataset is literature-focused. Domain validators perform documentation-completeness checks only. No experimental biosimilarity or formulation/stability conclusion is made.

## Evidence routing

- Scientific literature records: 7
- Methodology records: 1
- Negative test fixtures: 1
- Unclassified non-domain records: 0
- Records outside experimental biosimilarity/formulation-stability domains (literature, methodology, and test fixtures): 9
- Biosimilarity records: 0
- Formulation/stability records: 0

## Integration gaps

- QC-compatible records: 0
- Technical QC-readiness flags (includes negative test fixtures): 9
- Scientific/source human-review queue: 8
- Negative test fixtures excluded from scientific review: 1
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
