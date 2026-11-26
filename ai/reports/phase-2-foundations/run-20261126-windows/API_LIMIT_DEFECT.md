# Open API request-limit defect

Phase 1 observed HTTP 200 from `POST /v1/recommendation-plan` with 51 distinct valid ESCO claims and a configured maximum of 50. Phase 2 repeated the valid probe with the same result. The original schema requires a nonempty label for each claim. This result describes a particular documented request bound; the fix remains outside Phase 2. [Phase 2 probe](baseline-probe.json) · [Settings](../../../src/pathgraph_ai/settings.py) · [Request schema](../../../src/pathgraph_ai/api/schemas.py)

