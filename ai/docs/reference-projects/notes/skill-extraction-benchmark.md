# skill-extraction-benchmark

[Reference index](../INDEX.md) | [Transfer map](../TRANSFER_MAP.md)

**Purpose:** Independent ESCO skill-linking evaluation data.

**Upstream:** [https://github.com/jensjorisdecorte/Skill-Extraction-benchmark](https://github.com/jensjorisdecorte/Skill-Extraction-benchmark).

**Snapshot:** supplied ZIP `Skill-Extraction-benchmark-main.zip`; reported GitHub archive commit `19305c85e35a74fb2a5128d8ee3798b06470b596`. No upstream refresh performed. See [manifest](../manifest.json) for checksums and exact archive-to-Windows filename mapping.

## What is available

Contains TECH and HOUSE validation/test annotations plus TECHWOLF test annotations. This is a benchmark dataset collection, not an extraction-model implementation. README identifies ESCO 1.1.0 preferred labels.

## Start with these files

- [readme.md](../../../references/projects/skill-extraction-benchmark/readme.md)
- [data/tech_validation_annotations.csv](../../../references/projects/skill-extraction-benchmark/data/tech_validation_annotations.csv)
- [data/tech_test_annotations.csv](../../../references/projects/skill-extraction-benchmark/data/tech_test_annotations.csv)
- [data/house_validation_annotations.csv](../../../references/projects/skill-extraction-benchmark/data/house_validation_annotations.csv)
- [data/house_test_annotations.csv](../../../references/projects/skill-extraction-benchmark/data/house_test_annotations.csv)
- [data/techwolf_test_annotations.csv](../../../references/projects/skill-extraction-benchmark/data/techwolf_test_annotations.csv)
- [data/skills_en_label.txt](../../../references/projects/skill-extraction-benchmark/data/skills_en_label.txt)

## Proposed PathGraph bridge

Build a version-aware mapping to PathGraph ESCO IDs, retain the original partitions and distinguish skill-span detection from skill linking. Audit prior usage before treating any supplied test partition as untouched.

Targets:

- [ai/scripts/evaluate_external_skills.py](../../../../ai/scripts/evaluate_external_skills.py)
- [ai/src/pathgraph_ai/adapters/skill_extractor.py](../../../../ai/src/pathgraph_ai/adapters/skill_extractor.py)
- [ai/src/pathgraph_ai/adapters/lexical_resolver.py](../../../../ai/src/pathgraph_ai/adapters/lexical_resolver.py)

## Limitations found during inspection

The supplied README contains dataset counts and citation instructions; there is no model training code. Existing PathGraph external-skill evaluator should be inspected before adding a second loader.

## License and provenance

**Observed:** No license file supplied in archive. No LICENSE/COPYING file was found in this archive. Preserve the dataset unchanged for inspection and record terms as unverified; confirm dataset-specific permissions before incorporation or redistribution. Do not infer unrestricted rights from the repository being public.


**Status:** inspected for discovery and potential adaptation; not integrated, executed or performance-validated. Read relevant source before transfer; record selected files, changes, attribution and tests with any future implementation.
