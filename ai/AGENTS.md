# PathGraph AI

Mission. Build a prerequisite-aware, personalised learning-path engine for AI Engineer, Mobile Application Developer and Software Developer. Full-Stack Developer is retired from active serving. Preserve its historical evaluation fixtures. Other occupations stay loadable for compatibility.

Rules.

- Every task must change learner-visible behaviour or fix a verified defect. Show before/after output.
- Source and tests first. Documentation is limited to ai/docs/TWO_TRACK_RELEASE.md (at most 80 lines), ai/docs/DELTA.md and ai/docs/KNOWN_ISSUES.md. Do not create reports, ledgers, handoffs, gates or review procedures.
- Absent human reviewers never block work. Use evidence tiers and label machine-authored content as such.
- Never fabricate URLs, citations or results. Every reported number comes from a command you ran.
- Preserve determinism, prerequisite compliance, full essential coverage, API back-compat, and green tests.
- Do not tune on test splits. Tune on validation, evaluate on test once.
- Revert any change that worsens a golden metric and log it in one line.
- Prefer simple, measured methods over architectural complexity. Delete dead code.

Authoritative checkout.

- Use `D:\Center\Github_Profile\PathGraph` as the project root and its `ai` directory as the AI module. Before editing, confirm the current working directory, Git root and source write access in that checkout.
- Make implementation edits only in the authoritative checkout. Alternative implementation workspaces are prohibited, including clones, worktrees, copied source trees and relocated development. If source writes are blocked, report the exact failure and stop. Temporary verification output may contain results, never a second implementation.
- Run Python verification from `ai` with imports resolved to its `src/pathgraph_ai` directory. Report the actual edited source paths and distinguish verified source changes from commits and branch integration. Confirm the changes in the authoritative checkout before reporting integration.

Before finishing, run the full suite and the golden diff, update DELTA.md with numbers and reproduce commands, and list unresolved issues with severity in KNOWN_ISSUES.md.
