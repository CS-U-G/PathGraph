# Judgment intake and adjudication

The custodian runs these procedures in a private workspace. The tuning agent receives approved development material and aggregate validation or test outputs as allowed by the protocol. Use exact frozen case IDs, option IDs and versions, stage one independent reviewer pair per assigned cohort, and retain a private cross-cohort coverage ledger.

1. Before review, attested staff check nomination, qualifications, role scope, conflicts, blinding and access. Record access and the frozen packet hashes. Record each receipt with the [receipt template](templates/receipts.csv) and keep an immutable raw copy of the original submissions. Use a different filename and receipt for a corrected submission.
2. Use the included validator on independent receipt directories. It checks exact expected IDs and row completeness, allowed values, rubric consistency, required rationales, different reviewer codes, declared scope and independence fields. Keep input copies and summaries private. A technical pass confirms fields and consistency. Human verification of declaration truth and access remains a separate step.
3. Measure agreement **before** adjudication. Report exact agreement and quadratic-weighted Cohen's kappa for ordinal relevance (0–3) and uncertainty (low to high). For nominal fields, including readiness, constraint fit, feasibility and prerequisite classifications, report exact agreement and unweighted Cohen's kappa. The script reports denominators and null kappa if expected disagreement is zero. Report pair and role scope. With mixed reviewer pairs, do not pool pair identities as a single rater. For confirmatory analysis, predefine a multi-rater measure or report per-pair agreement and role slices.
4. Send each disputed case or pair first without counterpart judgments to a qualified adjudicator. Record that initial assessment. Then reveal the pseudonymized disagreements and retain both original decisions and the resolution. Require resolution of differences in study-now relevance, readiness, constraint fit or goal feasibility and document remaining uncertainty. Investigate flagged career, difficulty or uncertainty differences when they affect interpretation. For prerequisite review, resolve classification, direction, mapping, source, scope and acceptance differences. If evidence remains insufficient, request clarification or document prospective exclusion before scoring. Do not average away hard prerequisite disputes.
5. Review every assigned cohort for missing records and nonqualifying reviewers. Resolve all required flags, freeze adjudicated judgments and any exclusions, and bind versions, rubrics, code and receipt hashes in the custodian's manifest. Preserve old versions. Do not estimate missing labels or release unadjudicated labels as a locked reference.

## Commands

Run from `ai/`. The examples use a private workspace provisioned by the custodian. The output path must be new. Cases or judgments are never copied automatically to this repository.

```powershell
$phase3 = 'reports/phase-3-review-preparation/run-20261126-windows'
$private = '<custodian-controlled-workspace>'
.venv/Scripts/python.exe -B "$phase3/validate_intake.py" "$private/intake.json" --report "$private/intake-check-v1.json"
.venv/Scripts/python.exe -B "$phase3/validate_submissions.py" prepare-forms --packet-a "$private/packet-A.json" --packet-b "$private/packet-B.json" --destination "$private/forms"
.venv/Scripts/python.exe -B "$phase3/validate_submissions.py" study --partition development --packet-a "$private/packet-A.json" --packet-b "$private/packet-B.json" --submission-a "$private/receipt-A" --submission-b "$private/receipt-B" --report "$private/study-intake-v1.json"
.venv/Scripts/python.exe -B "$phase3/validate_submissions.py" prerequisites --packet "$private/prerequisite-packet.json" --submission-a "$private/edge-receipt-A" --submission-b "$private/edge-receipt-B" --report "$private/prerequisite-intake-v1.json"
```

Study receipt directories contain `attestation.json`, `judgments.csv` and `case-notes.csv`. Prerequisite receipt directories contain `attestation.json` and a filled `decisions.csv`. For study packets, use the frozen [packet JSON example](../../phase-2-foundations/run-20261126-windows/review/reviewer-A/packet.json) as the schema and give the A/B files the same content and IDs in independently shuffled orders. The optional `prepare-forms` command produces blank, prefilled-ID forms after verifying both input views. The `study` command refuses a Phase 2 dry-run packet under a fresh split label. The custodian must still verify the origin of future packets and actual split control.

Exit code 2 indicates malformed, incomplete or ineligible declarations. Keep the rejected submission privately and request correction, replacement or clarification as appropriate. Intake exit code 3 indicates flagged duplicate/group patterns for manual review. Empty collection validates the template and reports `empty_pending_collection`. A passed technical check never changes benchmark or graph status.

