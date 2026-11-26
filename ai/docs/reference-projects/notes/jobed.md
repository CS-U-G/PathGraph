# jobed

[Reference index](../INDEX.md) | [Transfer map](../TRANSFER_MAP.md)

**Purpose:** Job-course-skill graph construction and uncertain KG modelling.

**Upstream:** [https://github.com/team611/JobEd](https://github.com/team611/JobEd).

**Snapshot:** supplied ZIP `JobEd-main.zip`; reported GitHub archive commit `61e46bf83b3b2325ee6dc4b4e26c55405a2202fd`. No upstream refresh performed. See [manifest](../manifest.json) for checksums and exact archive-to-Windows filename mapping.

## What is available

Notebook stages cover skill extraction/filtering, job-course-skill triples, graph splits, uncertain KG embeddings and temporal inference. Read the triples notebook before the model notebooks.

## Start with these files

- [2-KG_Triples_Construction.ipynb](../../../references/projects/jobed/2-KG_Triples_Construction.ipynb)
- [3-2_KG Modeling | KG_spliting.ipynb](../../../references/projects/jobed/3-2_KG%20Modeling%20_%20KG_spliting.ipynb)
- [3-3_KG Modeling | KG_Embedding.ipynb](../../../references/projects/jobed/3-3_KG%20Modeling%20_%20KG_Embedding.ipynb)

## Proposed PathGraph bridge

Map its entity types and uncertain relation scores to PathGraph IDs and explicit provenance; test on a separate graph. Candidate associations must not become hard prerequisites without validation.

Targets:

- [ai/src/pathgraph_ai/pipelines/build_dataset.py](../../../../ai/src/pathgraph_ai/pipelines/build_dataset.py)
- [ai/src/pathgraph_ai/domain/knowledge_graph.py](../../../../ai/src/pathgraph_ai/domain/knowledge_graph.py)
- [ai/src/pathgraph_ai/recommenders/resource_catalog.py](../../../../ai/src/pathgraph_ai/recommenders/resource_catalog.py)

## Limitations found during inspection

Notebooks reference Google Colab/Drive, private-looking absolute paths and intermediate datasets absent from this archive. The split notebook writes all_ents to all_rels.json; investigate this apparent mapping error before reuse. This is reference material, not a ready-to-run PathGraph module.

## License and provenance

**Observed:** MIT. Preserve the supplied MIT copyright and license text. Windows-invalid vertical bars in notebook filenames have been replaced; byte content is unchanged and every mapping is in manifest.json.

- [LICENSE](../../../references/projects/jobed/LICENSE)

**Status:** inspected for discovery and potential adaptation; not integrated, executed or performance-validated. Read relevant source before transfer; record selected files, changes, attribution and tests with any future implementation.
