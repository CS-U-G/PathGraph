# PathGraph three-track release

Gradio lists the three career goals below. FastAPI advertises the same ordered list at `/health`. Clients can still request compatible ESCO occupations by canonical ID.

| Active career | Official ESCO v1.2.1 label | Canonical target ID |
| --- | --- | --- |
| AI Engineer | artificial intelligence engineer | `http://data.europa.eu/esco/occupation/35553663-deab-4d9a-bf22-15c1625d28e8` |
| Mobile Application Developer | mobile application developer | `http://data.europa.eu/esco/occupation/2ed56c3f-61d6-4f7e-9ef8-8849eb102e4c` |
| Software Developer | software developer | `http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1` |

Saved Full-Stack Developer targets (`pg:career/full-stack-developer`) now return HTTP 400 with `INVALID_TARGET_OCCUPATION` and a message to select a new career. Existing clients can still submit the legacy `target.stack` field. The archived curriculum and its prerequisites remain available to historical evaluations.

The registry ties each product label to its ESCO record and curriculum. `scripts/build_dataset.py` regenerates the ESCO records and relationships from the raw inputs. The graph validates each label and requires source relationships for each featured career. It retains the original ESCO relation even when a curriculum gives an optional ESCO skill more weight.

Mobile Application Developer begins with programming and moves into mobile operating systems, interface design, lifecycle, state, navigation, storage, testing and release. The supplemental competencies are machine-authored. Programming precedes Data structures and Object-oriented programming where the graph admits corroborated hard edges. Advice about lifecycle, state and persistence is drawn from Android architecture guidance and can affect the plan order. The optional Flutter sequence introduces Dart first.

AI Engineer keeps its established curriculum and uses an Additional ESCO requirements stage for unmapped essentials. Software Developer keeps its programming, algorithms, testing and software design sequence, including alternative first languages. Study Now filters for readiness based on confirmed learner evidence. The full curriculum can show the prerequisites a learner must work through first.

Gradio displays confirmation prompts for ungraded and CV-derived claims and for conflicting ratings that affect prerequisites. The mobile plan links to verified Android and Flutter guides. The optional MiniLM experiment uses the paths and pinned digests in `ai/models/all-MiniLM-L6-v2/pathgraph-model.json` and builds a local index keyed to the model and current catalogue. The regular path uses lexical matching and confirmation.

To restore the optional local model, obtain the ONNX and tokenizer files from the model repository and exact revision named in `pathgraph-model.json`. Verify their SHA-256 digests before putting them at the relative paths recorded in that manifest. Install the serving extras and set `PATHGRAPH_AI_LOCAL_MINILM_ENABLED=true` for the optional service path. On first start the linker builds `computing_embeddings.npz` from the current catalogue. A valid existing cache can be reused.

See [DELTA.md](DELTA.md) for runtime results and reproduction commands and [KNOWN_ISSUES.md](KNOWN_ISSUES.md) for release limitations.
