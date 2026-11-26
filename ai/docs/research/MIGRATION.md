# Research migration and verification

Date: 2026-11-26. Repository: `D:\Center\Github_Profile\PathGraph`.

## Scope and retention

The original flat folder contained 23 PDFs and an empty INDEX.md. The catalogue now contains 23 retained PDFs representing 22 works, grouped into eight domains. No PDF contents were edited and no duplicates were deleted. File naming is `YEAR-VENUE-Short-Title.pdf`, with edition suffixes where needed. Publication venue and stored edition are distinct: a KDD work can be an arXiv v1 file.

`manifest.json` is the authoritative original-to-current path map and SHA-256 inventory. Use it to reverse a move if necessary, after checking that the original path is unoccupied. Both CSEAL copies have matching title, author list and DOI, but different hashes. The published copy is the default citation; the arXiv v1 remains a separate bibliography entry.

Metadata was checked against local title blocks and publication headers, not guessed from filenames. Publisher records additionally checked LECDPR (IJCAI 2026, DOI 10.24963/ijcai.2026/567), KnowLP (AAAI 2026), SRC (AAAI 2023) and the KG-system design paper (2023). The XML extraction arXiv record confirms workshop acceptance, while the local file remains labeled as a preprint. ACM DOI pages were not all reachable through web retrieval; local ACM reference blocks establish LIGHT and the educational generalization paper's 2025 venues and identifiers. External link reachability is not comprehensively certified.

## Rights

The five journal PDFs from MDPI and IJICTE state CC BY in the supplied files. Other papers retain their source copyright notices; no blanket redistribution permission is asserted. This task neither commits nor publishes PDFs. Review terms for the particular edition before a future public commit.

## Validation and handoff

Run `python ai/docs/research/validate_research.py` from the repository root. The validator checks PDF count, hashes, bibliography coverage, citation keys, relative Markdown links/anchors, original-file relocation and preservation of the original ai/AGENTS.md prefix. It uses only Python's standard library and does not run models or alter evaluation ground truth.

The task also compares pre-existing repository files against a pre-migration checksum snapshot to verify scope. Existing source code, dependencies and benchmark files are outside the allowed migration write set. No recommendation-quality improvement is claimed, and model tests/benchmarks are not run for a documentation-only change.

Next research task: choose an experiment from RESEARCH_GAPS.md, verify its target in IMPLEMENTATION_MAP.md and establish independent labels and baselines before implementing an algorithm.
