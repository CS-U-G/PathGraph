# Occupational prerequisite independent review

The [review evidence packet](reviewer-evidence.json) contains the nine inspected source passages with URL, location, access date, curriculum scope, named occupation and canonical ESCO endpoint labels and IDs. It is a byte-identical copy of the Phase 2 blinded evidence packet. It omits all provisional agent classifications, disposition and prior decisions.

The custodian provides this packet and [decision template](decision-template.csv) to two independently qualified people per pair. Assign WEB-01 through WEB-03 to web/interface reviewers, DATA-01 through DATA-03 to data-science reviewers, and CLOUD-01 through CLOUD-03 to cloud reviewers. If the same people cannot cover all domains, stage a restricted subpacket and matching rows per reviewer pair using the original IDs. Keep one [attestation](../templates/reviewer-attestation.json) and immutable receipt per person per cohort. The current template has nine blank rows. The custodian must ensure that every pair has two independent responses across cohorts.

1. Inspect the current source at the cited location. Record whether the exact passage is verified, mismatched or unavailable. Use a second authoritative source if needed and identify it in the rationale. Record the actual supported learning activity and note whether the source merely describes progression, environment access or recommendation.
2. Rate each ESCO endpoint separately. `exact` means the canonical skill matches the source concept. `narrower` or `broader` describes the ESCO endpoint relative to the source concept. Use `wrong` or `uncertain` where no defensible mapping exists. Confirm if the educational relationship is in the proposed direction, reversed, neither or uncertain.
3. A **hard** prerequisite is necessary for the defined activity and stated learner context. An **advisory** relationship helps preparation or can be substituted. **Similarity** describes overlap or related content without a verified prerequisite relationship. **Uncertain** means evidence, scope, mapping or direction is incomplete. Record the narrowest defensible course/provider/goal scope and avoid extrapolating course conditions to the whole occupation.
4. Choose `accept_scoped`, `reject` or `request_more_evidence`. An acceptance applies only to the specific candidate and scope. Required access to a lab or cloud account is a constraint to model separately from pedagogical order. Record unresolved uncertainty, any alternatives and what would change the decision.
5. Preserve individual decisions. Use the [adjudication log](adjudication.csv) to reconcile differences. The custodian compares final decisions with Phase 2 provenance and distinguishes the three existing-pair corroborations from the six new candidates. A corroboration can strengthen source provenance. It carries no instruction to add a duplicate graph edge.

| Field | Allowed values |
| --- | --- |
| Source check | `verified`, `mismatch`, `unavailable` |
| Scope fit | `within_claimed_scope`, `narrower_scope`, `out_of_scope`, `uncertain` |
| Each canonical mapping | `exact`, `narrower`, `broader`, `wrong`, `uncertain` |
| Direction | `as_proposed`, `reversed`, `neither`, `uncertain` |
| Classification | `hard`, `advisory`, `similarity`, `uncertain` |
| Decision | `accept_scoped`, `reject`, `request_more_evidence` |
| Uncertainty | `low`, `medium`, `high` |

Every row needs a rationale. State confirmed scope for an accepted pair. Give the missing evidence for a request. A later, explicitly separate graph-admission decision requires approved scope representation, canonical validity, deduplication, contradiction and cycle checks, and positive/negative readiness runs through serving entry points. Until then the ledger stays provisional and any approved narrow instructional relation remains scoped evidence only.

