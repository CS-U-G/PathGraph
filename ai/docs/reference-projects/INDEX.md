# Reference projects for PathGraph

Four supplied ZIP snapshots were organized on 2026-11-26. Read a domain note first, then the relevant source files. These projects are references for closing implementation gaps; none was integrated or executed by this organization task.

| Project | Relevance | Observed license | Read first |
|---|---|---|---|
| beir | Retrieval benchmarking and consistent relevance metrics | Apache-2.0 | [project note](notes/beir.md) |
| jobed | Job-course-skill graph construction and uncertain KG modelling | MIT | [project note](notes/jobed.md) |
| recsys2019-evaluation | Reproducible recommenders, tuned baselines and holdout evaluation | AGPL-3.0; bundled components vary | [project note](notes/recsys2019-evaluation.md) |
| skill-extraction-benchmark | Independent ESCO skill-linking evaluation data | No license file supplied in archive | [project note](notes/skill-extraction-benchmark.md) |

## Locations and workflow

- [Extracted source folders](../../references/projects/): ready for direct inspection, with Windows-safe names.
- [Original ZIP archives](../../references/archives/): retained byte-for-byte for provenance and recovery.
- [Transfer map](TRANSFER_MAP.md): reference solutions linked to actual PathGraph targets and validation needs.
- [Manifest](manifest.json): source URLs, reported archive commits, licenses, original member names and extracted-file checksums.
- [Research knowledge base](../research/INDEX.md): scientific evidence, separate from implementation references.
- [Validation record](VALIDATION.json): checks from this organization task.

Source snapshots and archives are local and intentionally Git-ignored to avoid adding approximately 693 MiB of extracted third-party content plus the original ZIPs to ordinary changes. Agents should search an explicit project path with `rg --no-ignore`, since default searches can omit ignored folders. The catalogue and notes remain trackable. Other machines need the matching archives/extracted snapshots; the manifest identifies exactly which versions to restore.

JobEd notebook names containing `|` were normalized to `_`; all content bytes and original names are preserved in the manifest. Notebook content was not rewritten, so internal filename assumptions may need adaptation when executing a future experiment. Git clones can replace these local snapshots in the future only after recording and reviewing the new version; these supplied ZIPs are not live upstream checkouts.

Before transfer, inspect the actual solution, compare its assumptions with PathGraph, record the source version/license and validate the adaptation against independent labels and existing safety requirements. Separate paper claims, source-code observations and PathGraph measured results. Public accessibility alone does not establish identical reuse terms across these projects or their datasets.
