# PathGraph AI engineering audit and upgrade

10 November 2026 · English ESCO 1.2.1 · CPython 3.13.7 on Windows

## Starting point

The comparison starts from local `feat/recommendation-benchmarks` at `cae664de0ad559e603145b061a8062e9be36f204` with the existing working changes applied. GitHub's `main` was verified at `3f6b3515f21c5d0940d285c429a32e9e9c305077`. It contains a merge commit with the same tree as local HEAD. The cached feature ref equalled local HEAD and the corresponding live remote branch was absent. There were no local commits ahead of the verified remote main. The index was clean.

The six pre-existing tracked edits covered the optional-skill budget, essential-first ordering, persona label corrections, the generated benchmark reports and pytest fixture binding. Pre-existing untracked experiments, validation reports and the repository-level `audit/` directory were also present. The original code and test changes used for reconstruction are in [local-baseline.patch](local-baseline.patch). The comparison used the same processed ESCO files and seed file on both sides. The original suite passed **386 tests** from the reconstructed tree.

The upgraded AI suite passed **434 tests**. A separate loopback smoke test started the service through `python -m pathgraph_ai.api`, checked the graph startup event and verified a successful HTTP extraction with its structured completion event.

## Architecture and findings

| Stage | Original working tree | Upgrade and boundaries |
| --- | --- | --- |
| CV evidence | `/api/v1/skills/extract` returned 501. The recommendation endpoint already accepted canonical IDs or labels. | A startup-built exact mention index links bounded English plain text to ESCO. Whole-token matches, technical symbols, common negation and context cues, and URI deduplication reduce avoidable false positives. Decoding files, OCR, generalized negation, and measuring proficiency require separate inputs. |
| Competency linking | Preferred labels, aliases and RapidFuzz fell through to a single ID. Punctuation collapsed distinct languages. Single-entry preferred-label indexes lost collisions and alias rows could hide ambiguity between concepts. | Unicode normalization retains meaningful dots, plus signs and hashes. Ambiguous concepts abstain, fuzzy ambiguity compares distinct URIs, and two observed broad-to-specific alias mappings are excluded. The resolver caches token-sorted vocabulary keys for fuzzy scoring. Exact-only resolution is configurable. |
| Graph and gap | 96 computing occupations, 13,939 skills and 5,976 requirement edges. Taxonomy and associations had their own layers. The hard prerequisite layer admitted inferred and recommended edges. Two gap implementations serve different purposes. | The primary planner uses level gaps for canonical claims. The direct gap API compares canonical URI sets and rejects unknown identifiers. Hard ordering uses only strict reviewed edges by default. An explicit switch admits inferred strict edges for offline comparison or local experiments. |
| Curriculum | The production planner used topological ordering, target-weighted gaps and optional budgeting. Ancestor closure traversed behind mastered nodes, duplicate claims were order-dependent, and the 50-step cap silently dropped gaps. The direct path generator could append cycle members. | Required closure stops at mastered boundaries and rejects dangling ancestors. Strict cycles prevent graph publication. Both sequencing routes omit unsafe steps. The serving planner is uncapped and uses stable URI tie-breaks. Conflicting reports for one skill take the lower proficiency. Relevance is a requirement and prerequisite heuristic. The contract's demand field is ESCO versatility, a transferability proxy. |
| Resources | The live API emitted curriculum skills and reasons. There was no learning resource catalog. | A separate endpoint maps ordered canonical IDs to five manually selected publisher tutorials and reports uncovered skills. It preserves path order and deduplicates input. The catalog makes no network requests. |
| Experiments | BKT, DAG-BKT, PFA, career ranking, beam search, Pareto scoring, simulated evidence and semantic gap suggestions existed off the serving path. Embedding CLI and ONNX export placeholders coexist with a working offline embedding builder and precomputed matrices. | The serving path remains CPU-only and lexical. Offline semantic candidates remain suggestions. BKT and learned reranking require appropriate independent evidence, and none of these experiments supplies prerequisite labels. |

The prerequisite seed has **125 inferred strict edges and zero reviewed edges**. A review requires a strict relation, manual or validated provenance, a reviewer and an evidence source. The loader verifies the admitted graph is acyclic. The default seed therefore yields a dependency-free plan over the known requirements. The response flag `prerequisite_satisfied` describes the admitted graph for that step. Report prerequisite coverage separately.

## Evaluation

The skill fixtures are authored, versioned regression examples. The 32 linking queries comprise 24 answerable and eight abstention cases across preferred labels, aliases, symbols, a typo, paraphrases and out-of-scope terms. The 14 text excerpts contain 21 positive skill IDs plus negation, contact text and collision cases. No personally identifying CV data was used. Mention metrics compare canonical URI sets and do not score exact spans. The original 501 endpoint has no meaningful extraction quality score.

| Linking arm | Correct links | False links | Micro precision | Positive recall@1 / MRR | Micro F1 | False accepts on abstention cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original lexical | 17 | 4 | 81.0% | 70.8% | 0.756 | 3/8 |
| Upgraded exact only | 18 | 0 | 100% | 75.0% | 0.857 | 0/8 |
| Upgraded exact and fuzzy | 19 | 0 | 100% | 79.2% | 0.884 | 0/8 |

The upgraded extractor returned 21/21 expected IDs with zero extra IDs on the 14 excerpts. The upgraded lexical resolver abstained on all five held paraphrases. The fuzzy stage recovered one misspelling beyond exact resolution on this fixture. These numbers measure the authored cases. They establish neither general CV accuracy nor calibrated confidence.

For the planner, the benchmark runs all 96 roles with empty profiles and the five pre-existing personas. Every arm receives the same requests. Coverage compares scheduled skills with all below-target essential ESCO requirements. Relevance metrics use ESCO-derived gains of 1.0 for essential and 0.4 for optional gaps, so an external prerequisite receives zero gain even if it is useful. A separate invariant check walks the returned path and verifies that admitted predecessors are possessed or precede each step.

| Planner arm | Mean essential coverage, empty / personas | Admitted edges | Edge occurrences checked, violations | Reproduced across two hash seeds |
| --- | --- | ---: | --- | --- |
| Original, inferred and 50-step cap | 99.51% / 96.33% | 125 | 1,561, 0 | No |
| Upgraded, inferred and 50-step cap | 99.51% / 96.33% | 125 | 1,575, 0 | Yes |
| Upgraded, inferred and uncapped | 100% / 100% | 125 | 1,659, 0 | Yes |
| Upgraded, reviewed and 50-step cap | 99.76% / 96.67% | 0 | 0, undefined rate | Yes |
| Upgraded, reviewed and uncapped | 100% / 100% | 0 | 0, undefined rate | Yes |

The matched inferred-and-capped arms isolate planner changes. Coverage is equal. Empty-profile taxonomy nDCG@10 was 0.6701 → 0.6705 and persona nDCG@10 was 0.7515 → 0.7509. The small changes do not support a ranking improvement claim. Removing the cap restores essential coverage with or without inferred prerequisites. The reviewed uncapped policy reaches 66 steps at maximum on this workload. The inferred uncapped variant reaches 71. Every arm emitted zero duplicate or unknown skills.

Resource links are manually selected for exact topical alignment. The catalog covers five of 13,939 ESCO skill IDs, including 7/2,513 steps in the default empty-profile paths and 1/160 persona steps. The sources were checked against the publisher pages. Independent ratings of course quality, level and outcomes are pending. [Python tutorial](https://docs.python.org/3/tutorial/) · [JavaScript guide](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide) · [CSS basics](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics) · [SQL tutorial](https://www.postgresql.org/docs/17/tutorial-sql.html) · [C# introduction](https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/tutorials/)

| Warm serial operation | Median ms | p95 ms | Calls per second | Incremental Python peak |
| --- | ---: | ---: | ---: | ---: |
| Original lexical linking | 0.009 | 101.57 | 32 | 2.2 KiB |
| Upgraded exact and fuzzy | 0.007 | 14.07 | 254 | 1.9 KiB |
| Upgraded exact only | 0.010 | 0.016 | 92,453 | 2.0 KiB |
| Upgraded text extraction | 0.094 | 0.175 | 9,704 | 4.0 KiB |
| Original planner, inferred and capped | 1.450 | 2.183 | 687 | 145.5 KiB |
| Upgraded planner, inferred and capped | 1.037 | 1.702 | 944 | 146.7 KiB |
| Upgraded planner, reviewed and uncapped | 0.861 | 1.783 | 1,069 | 159.0 KiB |

The lexical allocation peaks exclude the loaded vocabulary. An additional local probe of the sort-key optimization held fuzzy outputs fixed on 97 queries and measured about 3.9 MB more retained Python allocations for the precomputed keys. The measurements describe this workload and host. The reported throughput is the reciprocal of mean serial call latency, rather than concurrent HTTP throughput.

[Skill ablation and timings](skill_ablation.json) · [Path ablation, resource coverage and timings](path_ablation.json) · [Pretrained model and taxonomy evaluation](models.md)

## Reproducing the comparison

From the repository root, create an empty scratch directory outside the checkout and extract the pinned source into it. Apply the captured baseline patch in scratch. The current working tree serves as the upgraded arm. The harnesses select the source in separate processes and read the same live processed data. Save those data files or check their digests against the paired report when reproducing later.

```powershell
$scratch = Join-Path ([System.IO.Path]::GetTempPath()) ('pathgraph-baseline-' + [guid]::NewGuid())
New-Item -ItemType Directory -Path $scratch | Out-Null
$archive = Join-Path $scratch 'baseline.tar'
git archive --format=tar --output=$archive cae664de0ad559e603145b061a8062e9be36f204 ai/src ai/tests ai/pyproject.toml contracts/fixtures contracts/ai.openapi.yaml knowledge/seeds
tar -xf $archive -C $scratch
$patch = (Resolve-Path 'ai/reports/engineering-upgrade/local-baseline.patch').Path
git -C $scratch apply --whitespace=nowarn $patch
Set-Location ai
python scripts/benchmark_skill_upgrade.py --baseline-src (Join-Path $scratch 'ai/src') --output reports/engineering-upgrade/skill_ablation.json
python scripts/benchmark_path_upgrade.py --baseline-src (Join-Path $scratch 'ai/src') --out reports/engineering-upgrade/path_ablation.json
python -m pytest -q
```

The JSON results include warm serial median, p95, throughput and traced Python allocation peaks. These measurements exclude HTTP, cold startup and native process memory for the lexical and graph arms. Model report RSS includes model runtime allocations. Use a fixed thread count and an otherwise idle host for capacity planning. Reproducibility of ordered paths excludes the response timestamp.

## Integration and independent validation

The primary API response shape is unchanged. Clients may receive more than 50 milestones and should render the full sequence. Confirm CV mentions before assigning proficiency. For direct sequencing, pass mastered skills explicitly if they should satisfy prerequisites. Handle 422 responses for malformed or unknown extended-route inputs and the uncovered URI list for resource lookup. The pinned constraints describe the tested serving and test environment. No learned model is required at startup. The .NET backend currently exposes a sample weather route, so contract and AI service tests establish readiness for integration, while a deployed end-to-end backend call remains to be built.

For a held-out study, collect consented and de-identified CV excerpts with two independent annotators. Label explicit spans, canonical IDs, negated and planned skills, unresolvable skills, and related-but-distinct distractors. Split by document and competency family. Tune thresholds on development data, then freeze the model, taxonomies, alias policy and index for the test split. Report strict span F1, entity F1, recall and precision at fixed candidate counts, MRR, answerable coverage and false accepts. Bootstrap by document.

## 10 November 2026 implementation and deployment verification

This pass adds content integrity, atomic publication, and dependency-aware reuse to embedding archives, expands inline guidance in the independent Gradio workbench, and supplies a Render Blueprint and Docker image definition. Legacy embedding archives without the integrity field remain readable, but cannot be cache hits. New writes include a SHA-256 over the ordered URI list and float32 matrix; the loader rejects altered payloads. The opt-in cache key covers the immutable model revision, source-content digest, entity type, serializer configuration, batch size, and NumPy/Sentence Transformers/Transformers/PyTorch/tokenizers versions. Corrupt or changed artifacts are rebuilt. Reuse is refused without a pinned revision.

The Docker image is configured for a repository-root build context so it can include both `ai/data/raw/` and `knowledge/seeds/prerequisites.csv`. It builds processed ESCO JSON during image creation, installs the serving extra against the repository's pinned constraints, binds using Render's runtime `PORT`, and exposes `/health`. No neural weights, CV uploads, or runtime-generated files need to persist across redeployments. `ai/render.yaml` is the Blueprint path; this workspace validated its YAML syntax but could not perform a Render schema check or container build because the Render CLI was unavailable and the local Docker engine was not running.

| Measurement | Result | Conditions and scope |
| --- | ---: | --- |
| Graph load | 0.202 s | CPython 3.13.7, Windows; local processed ESCO and seed files |
| Lexical resolver initialization | 0.413 s | 99,321 fuzzy-choice keys; same process after graph load |
| Working set after graph and resolver | 137.5 MiB | Includes Python and imported libraries; excludes API HTTP server and container overhead |
| Workbench recommendation case median | 4.679 ms | 10 attempts across five authored personas; graph load excluded, metric calculation included |
| Workbench case failures | 0 / 10 | Ordered output reproduced across both attempts for all five personas |

The 137.5 MiB local working set is below Render Free's published 512 MB RAM, but this is not a container capacity guarantee. The loaded API process, Linux allocator behavior, concurrent requests, and Render's runtime overhead were not measured here. Render Free also supplies 0.1 CPU, may spin down when idle, and uses an ephemeral filesystem. Treat it as an evaluation target and check live process metrics on the chosen service plan.

The latest lab run reports mean Precision@5 0.28, Recall@5 0.2671, NDCG@5 0.2581, and full essential coverage over five authored personas. These fixture metrics are not directly comparable with the separate `run_benchmarks.py` report, which uses a different metric protocol. The run remains a regression/evaluation signal, not evidence of population accuracy or learner outcomes. The historical paired planner benchmark above remains the only like-for-like before/after latency comparison (1.450 ms to 1.037 ms median under its matched configuration); the artifact integrity and UI guidance changes in this pass make no response-speed or accuracy claim.

| Validation | Outcome |
| --- | --- |
| Unit and graph tests | 406 passed |
| End-to-end integration and benchmark-runner tests | 9 passed |
| Lab pipeline and graph-view tests | 17 passed |
| Artifact persistence regression | Included in the passing unit suite; numerical round-trip preserved, tampering detected, cache hits skip model loading, changed dependencies invalidate, corrupt archives rebuild |
| `PORT` launcher check | Passed with a mocked server call using port 12345 |
| Render Blueprint YAML and Python compilation | Passed |
| HTTP endpoint tests / Gradio configuration test | Not completed: this Windows environment blocks the internal socket pair used by asyncio/Starlette/Gradio before app startup |
| Docker image / Render deploy | Not completed: Docker Engine unavailable; no Render credentials or deployment target configured |

The existing workbench calls real extraction, gap, path, graph, resource, and evaluation code. This pass adds descriptions and interpretation limits directly to key inputs and evaluation controls. Instantiating its Gradio Blocks UI could not be validated in this environment because Gradio's queue initialization attempts to create an asyncio socket pair; the pure pipeline and graph UI logic tests pass.

Independently review prerequisite necessity and direction with evidence, including no-edge controls. Evaluate accepted-edge coverage alongside violation rates so zero admitted edges cannot inflate quality. Have instructors grade next-step usefulness and resource topicality, difficulty and accessibility with the ranking variant hidden. Evaluate exact and fuzzy linking, dense candidates and fixed-shortlist reranking, and prerequisite and cap policy as separate arms. Record cold boot, steady-state RSS, p50 and p95 latency and throughput at realistic concurrency. Use the current fixture results as regression checks while that external evidence is collected.
