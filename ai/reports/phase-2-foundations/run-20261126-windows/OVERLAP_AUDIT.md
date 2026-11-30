# External skill benchmark overlap

The current external archive is the same source captured in Phase 1. This audit reads the five annotated CSV members in place. It uses the exact decoded sentence, the Phase 1 casefold/whitespace normalization and an additional Unicode NFKC normalization. All three definitions identify the same nine overlaps between validation and test. All occur in TECH. There are 1,246 distinct corpus-wide sentence groups and 764 with multiple annotation records, which often represent distinct mentions or labels. No same-partition cross-subset sentence overlap was found.

The nine overlapping sentences are identified below by the prefix of their normalized SHA-256 and exact source record locations in the two TECH CSV members. Logical record numbering starts at 1 after the header. The [full index](overlap-view.json) contains all hashes and archive-member names. This identifies the sentences without republishing the original job text.

| Sentence hash prefix | TECH validation records | TECH test records |
| --- | --- | --- |
| c8d561651880 | 70, 71 | 317, 318, 911, 912 |
| 64db15d8bd26 | 55 | 306, 681, 896 |
| b5cd7cc2f3ce | 68, 69 | 313, 314, 909, 910 |
| 0583644f03af | 72 | 913 |
| 868bb37cd44f | 74–77 | 914–917 |
| 13425bd9e339 | 157, 274 | 298, 823, 884 |
| bd52dfaecb7b | 153, 270 | 297, 819, 880 |
| 865108563854 | 164–168 | 329–332, 670–674 |
| 98209e515846 | 10–14, 50–54 | 302–305, 891–895 |

## Versioned evaluation view

`esco-jobtext-dedup-view-v1` quarantines all records in each cross-partition sentence group from both partitions. In the remaining records, only exact full-field annotation duplicates within each subset are collapsed to the initial record. Distinct mentions, label disagreements, and case/Unicode/whitespace variations in annotation fields remain available. This prevents loss of span evidence. The index maps retained records, eliminated duplicates and quarantine groups back to the original archive. Evaluate subsets separately. If pooling scores, weight normalized sentence groups once. The original validation/test names remain for provenance. This filtered view and its source have known evaluation exposure. Training exposure and near-duplicate source-document overlap are unverified.

| Subset | Original rows | Original sentence groups | Rows quarantined | Exact duplicates removed after quarantine | Retained rows | Retained sentence groups |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| TECH validation | 293 | 101 | 29 | 26 | 238 | 92 |
| HOUSE validation | 231 | 77 | 0 | 2 | 229 | 77 |
| TECH test | 1,164 | 425 | 40 | 90 | 1,034 | 416 |
| HOUSE test | 891 | 326 | 0 | 9 | 882 | 326 |
| TECHWOLF test | 588 | 326 | 0 | 4 | 584 | 326 |
| Total annotation rows | 3,167 | — | 69 | 131 | 2,967 | — |

The original archive had 155 exact duplicate annotation records when counted within subsets, including records in quarantined groups. NFKC/casefold/whitespace comparison of full annotations detected 156 repeats; the extra pair is HOUSE test records 515 and 516, whose span field differs before normalization. Both records are retained. Repeated sentence rows by themselves were not deleted where their annotations differ. [Index and counts](overlap-view.json) · [Builder](overlap.py)


