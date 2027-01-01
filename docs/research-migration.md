# Research migration report

**December 28, 2026 · Phase 2 baseline**

This report records the earlier counts and decisions. See the [Phase 3 comparison](phase3-migration.md) for the current catalog and [remaining gaps](phase3-gaps.md) for evidence that still needs work.

[Start a query](../knowledge-base/tools/README.md) · [25 subjects](../knowledge-base/research/systems.md) · [98 studies](../knowledge-base/research/README.md) · [Open work](research-gaps.md) · [Verification](verification.md)

The [December 29 function comparison](../knowledge-base/regional/cross-reference/README.md) follows this migration. It keeps the 86 reviewed mappings separate from new static candidates. Counts below describe the migration snapshot.

The Japanese index now covers all **26,246 original function records**. We can describe a specific role for 405 entries. Another 359 have partial evidence. The remaining 25,482 have no established purpose. Every entry can be found by ID, start or original alias, including one with a reversed range.

All ten components remain in place. The mod implementations, editor sources, terrain plans and original release inventories are unchanged. The [room preview](../terrain/flattened-terrain/authoring/reports/room-geometry/lab/) now compiles the C# used by the ordinary area tools directly. For exact Terrace and Meadow exports, [supply the original notes](../terrain/flattened-terrain/README.md#historical-package-templates) from the private handoff. All eight inventories passed with the preserved files. The six later v1.2.8 packages were checked against their manifests. They remain separate from the 36 reproducible historical packages.

## Before and after

We measured the earlier checkout from a byte-preserving snapshot of 1,266 files, including its file register. The comparison below uses the [original eight tables](../knowledge-base/indexes/) and [regenerated counts](../knowledge-base/validation/coverage.json). A zero in a newly introduced catalog means there was no such catalog in the earlier checkout. It says nothing about the amount of research already done in the original projects.

| No. | Measure | December 25 checkout | December 28 candidate |
| ---: | --- | --- | --- |
| 1 | [Full structural inventory](../knowledge-base/functions/README.md) | 0 rows locally. The private scan already contained 26,246. | 26,246 JPN v1.2 rows and 42,190 tag assignments in eight inventory files. |
| 2 | Functions with a documented entry role | 60 on a retrospective review of the old cards alone | 405 unique entries with an explicit name and an A-grade authority |
| 3 | Functions with partial evidence | 54 on the same retrospective review | 359, including [21 cases](../knowledge-base/functions/name-review.tsv) with an exact entry but insufficient evidence for a name |
| 4 | Functions with no supported purpose | 26,132 on that review | 25,482. This includes review-only and candidate-only rows. |
| 5 | [Object structures](../knowledge-base/objects/README.md) | 25 object cards, all U overall. No checked size register. | All 25 preserved, 34 A-grade object findings, and 35 bounded layouts, of which nine are native memory records. No claim of complete class recovery. |
| 6 | Confirmed fields | 90 of 159 field claims | 823 of 942 field claims have grade A. Of these, 812 have an exact indexed offset. |
| 7 | [Data tables](../knowledge-base/data-tables/README.md) | Eight knowledge-base tables. No original-table registry. | Eight retained plus 118 registered source tables. 88 have individual rows, two have summaries, one has a transfer review and 27 have identity records only. |
| 8 | [Function calls](../knowledge-base/functions/calls/) | No complete call graph | 197,424 matched call sites. Of those, 197,416 form 99,658 ordered function pairs. Eight lack a pair of owners. |
| 9 | [Cross-references](../knowledge-base/functions/references/) | No complete reference index | 726,237 unique source reference IDs in 46 files. They include the call candidates. |
| 10 | Distinct original reports | No unified document archive. 311 historical evidence records. | 10,977 distinct documents from 13,721 locations, including 5,381 report candidates. A report can describe several tests or repeat an earlier result. |
| 11 | [English technical studies](../knowledge-base/research/README.md) | Eight topic pages and eleven non-README component research pages | The earlier pages remain. Added 98 studies in 16 series, excluding guides and metadata-only entries. |
| 12 | [Evidence grades](../knowledge-base/validation/README.md) | 311 records with their original grades | All 311 retained. The 3,217 additional study findings use the same grades and separate method labels. See the table below. |
| 13 | [Regional function identities](../knowledge-base/regional/README.md) | Of 13 earlier three-way mappings, two identify exact function starts | 86 three-way entry identities supported by 90 records. JPN, USA and EUR have 86 each within this set. No complete Western inventory was found. |
| 14 | [System coverage](../knowledge-base/research/systems.md) | Eight historical topics | All 25 requested subjects contain studies and findings. An article can belong to several subjects. |
| 15 | Project coverage | 12 original source roots in the private project list | 17 contributing roots plus evidence from the source checkout. The table below separates themes and inputs. |
| 16 | [Cross-project references](../knowledge-base/research/connections.tsv) | Component links and 37 older associations to 19 native identities. No comparable editorial link table. | 171 explicit research links, of which 159 cross series. For 86 links the two ends have separate, identified upstream project sets. |
| 17 | [Research gaps](research-gaps.md) | 18 U evidence entries, 25 U object cards and two U function cards | These remain visible. The new findings include 80 U and 92 C. Other gaps include 295 disputed transfers and unknown regional layouts. |
| 18 | Material held back, inaccessible or duplicated | 2,663 private mapping rows without a destination, including build inputs | 2,744 duplicate document locations and 8,266 duplicate structured locations consolidated. 223 distinct documents kept wholly private, 27 source-only tables, zero missing cited sources. Other restrictions and remaining unknowns are described below. |

### How to compare function counts

The earlier checkout had 159 cards, including 81 with grade A. It lacked a complete local function list. We placed those cards against the Japanese inventory using the same address rules as today's review. Their 166 associations touch 135 unique ranges. Only 114 ranges have at least one A or B card. Of 61 starts supported by an A card, 60 meet the present naming test. The remaining 54 of 114 have partial evidence. `card_comparison` in the [generated statistics](../knowledge-base/validation/coverage.json) reproduces this comparison.

The historical inventory itself had zero preferred names. We checked every original ID, alias, start, end and pair of listing lines against the database and both historical exports. The historical TSV used an empty semantic status everywhere and SQLite used U throughout. The structural files consistently record U. The [current names](../knowledge-base/functions/names.tsv) and [research associations](../knowledge-base/functions/research.tsv) are separate. In all, 1,886 ranges have a placement of some kind and 970 have a placement beyond a review location. A hook, data pointer, code overlay or disputed target cannot create a new native function.

### How to read the grades

| Population | A | B | C | U | X | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier evidence, unchanged | 101 | 186 | 5 | 18 | 1 | 311 |
| Original function cards | 81 | 48 | 28 | 2 | 0 | 159 |
| Original field records | 90 | 43 | 24 | 2 | 0 | 159 |
| All field claims, including those above | 823 | 81 | 25 | 13 | 0 | 942 |
| New study findings | 2,695 | 216 | 92 | 80 | 134 | 3,217 |
| Table records with an individual overall grade | 439 | 345 | 83 | 1,903 | 23 | 2,793 |

These rows describe overlapping populations. One field can have more than one finding. A table row may quote an old card. Summing the columns would double-count evidence. The 14 Charge Blade moves and nine damage-event classes remain available in their original tables. The [revision register](../knowledge-base/research/corrections.tsv) preserves 283 prior claims and the records that correct, reject, replace or clarify them.

## Coverage by source project

The first two numeric columns describe the private archive, before and after deduplication within each project. The public receipts column counts safe document identities. The final two numeric columns count findings and English studies connected to that project through the [source registers](../knowledge-base/research/README.md). Shared documents and multi-source findings can occur on several lines.

| Project key | Original locations | Distinct documents | Public receipts | Findings | Studies | What was integrated and what remains open |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `knowledge` | 561 | 554 | 554 | 392 | 19 | [Native research](../knowledge-base/functions/README.md), [AI](../knowledge-base/research/monsters/README.md), original cards, tables and review queues. ABI and unresolved selection semantics remain scoped. |
| `cb-gp` | 389 | 332 | 332 | 126 | 5 | [Both Guard Points](../knowledge-base/research/guard/README.md), contact, phials and regional patches. Live direction and recoil coverage is limited. |
| `gp-release` | 134 | 72 | 72 | 7 | 3 | [Release qualification](../knowledge-base/research/guard/regional-and-abi.md) and patch comparison. These are release records and supporting notes. |
| `aed` | 46 | 45 | 45 | 58 | 5 | [AED recovery](../knowledge-base/research/guard/aed-recovery.md), motion clocks and model ownership. Natural guard contact remains open. |
| `gp-effects` | 1,426 | 1,287 | 1,278 | 211 | 11 | [Effect request through presentation](../knowledge-base/research/ring/README.md), audio, formation, age and video. The brightness cause remains open. |
| `gp-review` | 5 | 5 | 5 | 38 | 1 | [Independent display comparisons](../knowledge-base/research/ring/presentation.md). A display correlation does not identify a rendering cause. |
| `life` | 147 | 145 | 145 | 168 | 6 | [Native and custom healing](../knowledge-base/research/life/README.md), coverage and timer history. Nonpositive input reachability is unresolved. |
| `qol` | 318 | 268 | 263 | 366 | 13 | [Q1–Q22](../knowledge-base/research/qol/README.md), including the Q13 alias and build-specific integrations. Full Q22 gameplay coverage is open. |
| `layered` | 639 | 187 | 184 | 247 | 7 | [Equipment and appearance](../knowledge-base/research/appearance/README.md), 40 outfits, editing, text and saving. Identical item swaps remain ambiguous. |
| `valor` | 845 | 495 | 493 | 165 | 15 | [Native and custom actions](../knowledge-base/research/valor/README.md), Hunter Arts, effects and [v1.2.8](../knowledge-base/research/valor/regional.md). Test build identities differ in some paths. |
| `damage-3gx` | 1,075 | 818 | 812 | 323 | 12 | [P7 and plugin rendering](../knowledge-base/research/damage/plugin-rendering.md), [cost and retirement](../knowledge-base/research/performance/README.md). Three original inputs remain necessary. |
| `damage-cro` | 6,379 | 5,909 | 5,902 | 327 | 16 | [Native display](../knowledge-base/research/damage/native-cro.md), [CPU records](../knowledge-base/research/renderer/README.md) and [recovery](../knowledge-base/research/recovery/README.md). Final output and a full build remain open. |
| `render-review` | 0 | 0 | 0 | 5 | 1 | [Owner lifetime](../knowledge-base/research/recovery/owner-lifetime.md) from three structured records. No separate narrative was present in this input set. |
| `terrain` | 1,196 | 536 | 334 | 176 | 6 | [Editor and Flattened Terrain](../knowledge-base/research/maps/README.md), collision, placement, lighting, room travel and resource routing. First-transfer support is incomplete. |
| `unified-framework` | 258 | 189 | 189 | 25 | 3 | [Native loader and Shared Adapter](../knowledge-base/research/adapter/README.md), ABI and feature isolation. Hardware coverage is build-specific. |
| `aggro` | 178 | 134 | 134 | 44 | 5 | [Large-monster interaction](../knowledge-base/research/monsters/aggro-experiments.md), actor state and peer HP. No new experiment was started. |
| `hd` | 125 | 108 | 108 | 181 | 7 | [High resolution and single screen](../knowledge-base/research/display/README.md), controls, text and menus. Full-playthrough coverage remains open. |

Two paths referred to the same early Charge Blade project and count once. The checkout supplies additional source and implementation evidence. File formats span [the resource series](../knowledge-base/research/resources/README.md), equipment, terrain, effects and HUD research. The [16 series](../knowledge-base/research/README.md) organize the papers independently of the project folders.

This is a coverage statement for a saved collection. The archive preserves the original bytes of every admitted document, including historical notes and reports recovered from archive members. The English studies describe the reviewed evidence. They do not claim that every archived sentence has received a separate technical or release review. A project percentage would imply a complete known list of experiments, which the records do not provide.

## Corrections that affect development

1. **Function boundaries and call targets.** The [last inventory row](../knowledge-base/functions/README.md) has a reversed interval. Two AI references disagree with the decoded targets. All three remain queryable without supplying false range or call edges. The broader source call table also included 17,549 conditional branches.

   A [line-by-line check](../knowledge-base/functions/README.md#what-does-the-instruction-count-measure) matched all 3,379,263 indexed locations to the original listing. The historical instruction count includes 162,238 rows with explicit data labels. Another 40,942 address lines appear only in the listing. Three original starts are two bytes before the first indexed row. The final header has no indexed body. We retained the original identities and ranges.
2. **Conflicting historical identifiers.** The [ten review packets](../knowledge-base/research/methods/identity-recheck.md) agree with 372 source rows. Packet 010 belongs to queue ID 007. Its JSON window hash differs in two characters even though all 71 source rows and the independent TSV digest match.
3. **Life and damage.** The comparison at `0x00BD1BA8` checks eligibility. The signed hit amount has a different source. The JPN recovery call at `0x00BD1C08` precedes the presentation hook at `0x00BD1C18`. The [host arithmetic check](../knowledge-base/research/life/versions.md) finds a difference at nonpositive inputs, with no evidence that the event reaches that path in play.
4. **Regional evidence.** [Q22 and outfits](../knowledge-base/regional/README.md) have matching regional site checks. Five of six Q22 linked test programs differ from the corresponding later release ELF digest. Keep the older results attached to the tested programs.
5. **Visual evidence.** [CPU submission](../knowledge-base/research/recovery/submission-and-consumption.md), [the consumer](../knowledge-base/research/renderer/consumer-packets.md) and [visible presentation](../knowledge-base/research/ring/video.md) have distinct proof requirements. A number in a queue gives no proof of final pixels or an individual hit's final HP loss.

## Traceability and private material

The intake recorded 264,991 file, container, member and boundary entries across the 17 contributing roots. The archive preserves 13,721 document locations using one exact local copy per SHA-256. Of 10,977 distinct documents, 10,754 have public metadata receipts. The 223 private-only documents consist of 203 old source snapshots, eleven project instruction files and nine outside references. No original report text is copied into the receipt table.

We also indexed **17,178 distinct structured files** at 25,444 locations across 14 of the projects. They include 15,574 JSON files, 514 JSON Lines files, 845 CSV files and 245 TSV files. The incoming locations comprise 16,449 study records, 2,372 tables and 6,623 supporting files selected by research-related filenames and checked for format and scope. The private index retains 8,266 additional locations for duplicate contents. It reuses 121 already stored files, including all 118 registered tables.

A matching digest connects these private records to 28 study source IDs, 27 earlier evidence IDs and 118 table IDs. Another search follows notes saved in the same folder. Proximity helps with discovery but cannot establish a citation. These file counts overlap other evidence groups. They do not add to the 98 English studies or to the count of graded findings.

The 926 source IDs in the studies resolve to 908 distinct contents and 1,145 checked locations. Of those IDs, 693 resolve to 680 distinct archived documents. The rest include source, tables, tools and other retained evidence. Every historical evidence ID was also matched. See [evidence origins](../knowledge-base/evidence/origins.tsv). Public links use portable IDs and digests. A citation identifies an input and its scope, without granting permission to distribute it.

We investigated 88 initial access or archive exceptions. The second pass found no missed report in 85 temporary directories. Two previously inaccessible items could be read under the original user account. One file with a ZIP suffix was a retirement notice. No unresolved access error prevented verification of a cited input. Separately, 51 removed historical editor ZIPs were reconstructed from retained fragments and verified with three saved plans. Earlier support files without a complete manifest have no reliable missing-file count.

The [release boundary](clearance.md) keeps original game files, databases, captures, personal paths, restricted third-party inputs and internal selection records private. The printed counts describe independent populations. Do not add source-only tables, duplicate locations and private evidence rows to calculate a fictitious total of missing files.

## Recheck the result

```sh
python -B tools/check.py
python -B knowledge-base/query.py --check --json
python -B -m unittest discover -s tests
python -B knowledge-base/query.py --native --id J12-19220
python -B knowledge-base/query.py --stage Q22 --type study
```

[Reconstruction and SQL examples](../knowledge-base/tools/README.md) explain which comparisons require original inputs. [Verification results](verification.md) list the separate source, package and editor checks. [Open research](research-gaps.md) records the remaining evidence limits. No game, emulator, debugger or console session was used to extend the evidence. No release or remote update was made.
