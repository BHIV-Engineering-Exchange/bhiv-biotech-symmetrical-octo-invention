# Day 3 Pharmaceutical Evidence QC Report

## Processing summary

- Run timestamp (UTC): 2026-12-22T11:37:32+00:00
- Evidence records processed: 8
- Source records: 7
- Claim records: 8
- Contradiction records: 3
- Framework schema valid: 7
- Framework schema invalid: 1
- Traceability issues: 0
- Records requiring human review: 8
- Provenance rows exported: 8
- Exceptions exported: 1

## Interpretation

Schema validity indicates conformance to the evidence-framework data structure only. It does not establish scientific validity, clinical efficacy, safety, biosimilarity, therapeutic equivalence, or regulatory approval.

The invalid record EV-008 is an intentional negative test case representing an unsupported therapeutic claim. It is retained and reported as an exception; it must not be represented as accepted evidence.

The current dataset is literature-focused. Domain validators perform documentation-completeness checks only. No experimental biosimilarity or formulation/stability conclusion is made.

## Evidence routing

- Literature records: 8
- Biosimilarity records: 0
- Formulation/stability records: 0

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
