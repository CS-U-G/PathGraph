# Collection template values

Use `YYYY-MM-DD` for the collection date, and positive whole minutes for the session duration. Source group identifies the originating document, intake cohort or other shared context. Scenario family groups near-equivalent tasks or versions of a shared prompt. Use random opaque codes made of letters, numbers, underscores or hyphens. Keep any link to an identity in the custodian's restricted collection system.

| Field | Values |
| --- | --- |
| Origin | `real`, `synthetic` |
| Learner level | `beginner`, `developing`, `transition` |
| Evidence source | `observed_task`, `self_report`, `course_mention`, `conflicting`, `unknown` |
| Constraint text | A short task-relevant description, or `unknown`. Use text like `free only` for cost and minimum tool/permission information. |
| Tags | `ambiguous_evidence`, `conflicting_evidence`, `instructional_blocker`, `environment_blocker`, `infeasible_goal`, `prior_mastery` |
| Consent | `consented`, `authorized_reuse`, or `not_applicable` for synthetic cases |
| Prior exposure | `verified_no_prior_case_exposure`, `exposed`, `unknown` |
| Partition | `unassigned`, `calibration`, `development`, `validation`, `locked_test` |

Start from [intake.json](templates/intake.json), append the [case-record.json](templates/case-record.json) structure per case in a private copy, and fill required fields. A JSON null in the one-case template invites collection. For unknown evidence, enter a structured statement with source type `unknown` and record what could resolve it. Maintain consent, role competency rubric decisions, and prior exposure rationale privately. The validator checks the declared values and grouping. It cannot establish consent, prior exposure or actual access control.

