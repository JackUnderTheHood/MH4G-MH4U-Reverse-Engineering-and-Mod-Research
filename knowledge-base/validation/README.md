# Evidence and verification

A grade answers “How well is this claim supported?” A method answers “How was it checked?” Record both. For example, a package can match its manifest exactly while the behavior of that build on hardware remains unknown.

## Grades

| Grade | Meaning | Example of the limit |
| --- | --- | --- |
| A | Confirmed in the stated scope | A field read and width can be proved while the meaning of a flag remains open. |
| B | Strong inference | Several paths agree on a role, with a missing observation or unresolved alternative. |
| C | Candidate | A possible explanation has a testable prediction. |
| U | Unknown | A structure or outcome still lacks identifying evidence. |
| X | Disproved | A result rejects an earlier claim or implementation in the recorded conditions. |

An earlier idea can be wrong even when its replacement has grade A. The [revision table](../research/corrections.tsv) gives each earlier claim its own `prior.` ID. Follow `rejects`, `corrects`, `replaces` or `clarifies` to understand the change. A newer build alone is insufficient to disprove an earlier result.

## Methods in the 11,312 study findings

| Key | Method | Findings | How to interpret it |
| --- | --- | ---: | --- |
| SA | Static analysis | 9,749 | Examined program or implementation structure. |
| NF | Native function analysis | 9,432 | Reviewed boundaries, callers, registers, data flow or other native behavior. |
| AR | Offline ARM replay | 8,224 | The retained evidence includes a replay under specified initial conditions. |
| RA | Resource analysis | 858 | Checked file layout, a parser, transformed data or resource dependencies. |
| RO | Runtime observation | 493 | A saved observation applies to the recorded build and session. |
| AZ | Azahar testing | 59 | The evidence explicitly names an Azahar test. Check the scope of the individual comparison. |
| HW | Luma3DS hardware testing | 11 | The record includes a physical-console observation. Some are player reports. |
| UR | User-reported observation | 120 | The player described an outcome. Record their conditions and any missing measurements. |
| OF | Other offline validation | 1,069 | Includes checks such as arithmetic, build comparisons and synthetic fixtures. |
| RE | Report review | 66 | A saved report records the comparison or limitation. |

A finding can have several methods. The counts are mentions of evidence types in the reviewed findings. They do not count play sessions or fresh tests. The [method lists](methods/) identify the evidence for each finding. The [platform register](platforms.tsv) records exactly what a named hardware or emulator result covers and includes the older evidence records. Preparing a Luma3DS package or replaying its code offline cannot establish that a console ran it.

## Follow an evidence chain

1. Find a [study](../research/README.md). Its `findings.tsv` gives the label, grade, build, method, locations, field owner, claim, limits, source IDs and page. A blank location or type makes no assertion.
2. Match the source ID in the adjacent `sources.tsv`. The digest identifies the source exactly. A [document record](../research/records/) links identical content across projects. Some source IDs describe code, tables or original evidence kept separately.
3. For the original 311 evidence rows, consult [origins.tsv](../evidence/origins.tsv). The 228 document and 23 table links point to indexed records. The remaining 60 preserve source digests without a matching public document or table. Reused inputs can have more than one evidence ID.
4. Follow the [links between studies](../research/connections.tsv) and [object links](../objects/relationships.tsv). Read the scope of the edge before moving a conclusion between a game, a reference title and a custom implementation.
5. Check [open issues](../../docs/research-gaps.md). For a disputed target look up the original reference, its transfer result and the caller. For a displayed number check the producer, consumer, GPU evidence and observed image separately. For damage distinguish an accumulated amount from the later HP write.

```sh
python -B knowledge-base/query.py --method HW --details
python -B knowledge-base/query.py --id QF377 --details
python -B knowledge-base/query.py --id prior.XF074 --details
python -B knowledge-base/query.py --id EV-BODY-DYN-001 --details
python -B knowledge-base/query.py --check --json
```

## Maintain the index

The [coverage file](coverage.json) is generated from the reviewed tables. `findings` counts claims, `registry` counts indexed records and directed links, and `graph` counts address references. `projects` follows the source tags, so a study can appear under several projects. `series` assigns each paper once. `systems` uses the [reviewed paper subjects](../research/subjects.tsv) and adds the open-questions topic for papers with unresolved or revised findings. Individual finding filters also use subject words. A tag is for navigation. It has no effect on the evidence grade.

When adding evidence, retain the previous ID and record a correction when needed. Supply an explicit method, a safe label and a matching digest. The source location and unchanged original belong in the private archive. Check exact entry roles, owner names and build-specific mappings before adding a name or merging aliases. Regenerate into a fresh folder and compare. Review any differences in the [import map](../../catalog/imports.json) before updating file hashes. See the [offline tools](../tools/README.md) and [release boundary](../../docs/clearance.md).
