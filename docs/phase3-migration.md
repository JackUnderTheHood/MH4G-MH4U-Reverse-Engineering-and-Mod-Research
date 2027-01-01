# Phase 3 research migration

The Japanese index still has 26,246 entries. We can now describe what 3,399 of those entries do. Among them, **3,392** also have a reviewed US and European start. Use [the case guide](../knowledge-base/development/README.md) for a gameplay question or [the regional comparison](../knowledge-base/regional/cross-reference/README.md) for a known address.

[Rebuild the index](../knowledge-base/tools/README.md) · [Development environment](development-environment.md) · [Reproduction](reproduce-128.md) · [Open questions](phase3-gaps.md) · [Scope audit](phase3-exclusions.md) · [Verification](verification.md)

## Compare like with like

The starting point is the [Phase 2 study set](research-migration.md) with the subsequent December 29 regional comparison. The same Japanese identities and original reference rows are retained. Numbers in the change column are signed differences. Falling counts can reflect a move into a stronger category.

| Measure | Phase 2 | Phase 3 | Change |
| --- | ---: | ---: | ---: |
| Japanese entry identities | 26,246 | 26,246 | 0 |
| Confirmed entry roles | 405 | 3,399 | +2,994 |
| Partial roles | 359 | 299 | −60 |
| Unknown purpose | 25,482 | 22,548 | −2,934 |
| Reviewed regional triples, A | 86 | 3,398 | +3,312 |
| Strong inferences, B | 19,148 | 18,489 | −659 |
| Candidate pairs, C | 5,798 | 3,522 | −2,276 |
| Withheld pairs, U | 1,214 | 837 | −377 |
| Japanese rows with two Western addresses | 25,032 | 25,409 | +377 |
| Original cross-references | 726,237 | 726,237 | 0 |
| Original matched call sites | 197,424 | 197,424 | 0 |
| Grade A object descriptions | 34 | 34 | 0 |
| Measured extents across all domains | 35 | 240 | +205 |
| Field claims | 942 | 4,725 | +3,783 |
| Grade A field claims | 823 | 4,606 | +3,783 |
| Grade A fields with an exact offset | 812 | 4,595 | +3,783 |
| Findings classified as format descriptions | 71 | 109 | +38 |
| English studies | 98 | 505 | +407 |
| Study series | 16 | 115 | +99 |
| Findings | 3,217 | 11,312 | +8,095 |
| Explicit connections | 171 | 185 | +14 |
| Connections between different series | 159 | 171 | +12 |
| Graph links | 29,049 | 126,672 | +97,623 |
| Records describing corrections | 241 | 247 | +6 |
| Links from earlier statements to revisions | 283 | 351 | +68 |
| Findings classified as unresolved | 71 | 72 | +1 |
| Original document receipts | 10,754 | 10,754 | 0 |
| Registered historical tables | 118 | 118 | 0 |
| Individual reviews of the 27 withheld tables in the new register | 0 | 27 | +27 |
| Reproducible compilation stages | 15 | 18 | +3 |
| Historical ZIP recipes | 30 | 37 | +7 |

The [coverage file](../knowledge-base/validation/coverage.json) counts each finding in its study once. Thirteen older regional index records remain searchable but share a record kind with some findings. They are excluded from the study total. The current grades are A 10,783, B 218, C 92, U 81 and X 138. Of the findings, 8,224 cite offline ARM replay. A replay can support several conclusions, and a single conclusion can have several sources. The [corrections](../knowledge-base/research/corrections.tsv) can also link more than one old statement to a result.

The [development case register](../knowledge-base/development/cases.tsv) introduces a separate measure of historical issues. It records 40 cases with 17 resolved within scope, 18 partly resolved and five open. Phase 2 has no equivalent case register. The 17 include earlier solutions that are now easier to find. Counting them as 17 new fixes would overstate the change. Similarly, a build stage or an archive variant can share a project with another stage. The repository still covers ten components.

## Hunter storage and appearance update

The [component review](storage-update.md) adds 115 instruction sites per region and 16 other findings across four studies. The 111 storage sites cover Q23 to Q25. Four more belong to visual material selection. Shared paths have several stage tags but count once in the findings. The new sites provide partial evidence for 70 more Japanese entries. The number with a confirmed role stays at 3,399. The inventory still covers 26,246 entries, and the historical release records are unchanged.

## From a hook to an operation

The 31 additional guild sites and four outfit sites occupy 23 Japanese intervals. 16 of the 23 intervals have a confirmed entry role. Independently, 21 have an A mapping and two have a B mapping. All 16 named entries have A mappings. Check the [guild handlers](../knowledge-base/research/native/guild-lists.md), [preset menu](../knowledge-base/research/native/presets.md) and [operation contracts](../knowledge-base/research/native/contracts.tsv) together.

The seven remaining intervals have evidence for local blocks. J12-12029, J12-17722, J12-17821, J12-18251 and J12-18283 have A mappings. J12-17191 and J12-17655 have B mappings. The latter includes a [separate leaf after the first return](../knowledge-base/research/regions/disagreements.md). These seven intervals contain eight hooks because J12-18283 contains both filters.

| Japanese handler | Native operation | Evidence a developer can use |
| --- | --- | --- |
| J12-18317 | Clear via J12-21764 | The dispatcher selects the row before the clear call. |
| J12-18318 | Write via J12-21838 | The hook follows the native write. |
| J12-18319 | Swap via J12-21791 | Both occupied rows must survive a move. A one-way copy loses one set. |

These names describe menu handlers. The operation they call and the extension's post-call work have separate addresses. Q12 gives a second example. At the [quantity selector](../knowledge-base/research/field_checks/selection.md), the adapter can direct an owned spare stone to a display path that the ordinary stock item ID would skip. The evidence describes that block. The encompassing Japanese function remains unnamed.

## Entry matching and calls

The [name review](../knowledge-base/regional/named-review.tsv) retains the earlier grade, the current grade and the clues behind each named row. Of the original 405 roles, 404 now have A triples. J12-19070 remains C. Six A triples have no approved Japanese name. Every previously filled pair retains both Western addresses. The [reference record](../knowledge-base/regional/cross-reference/sources.json) identifies the exact MH4UltimateDC revision and the files used to check US starts, symbols, instruction mode and European intervals. These checks use a local copy.

The [structural survey](../knowledge-base/regional/reach/README.md) covers 105,453 regional positions. Search that survey for starts outside the Japanese inventory. The [startup directory](../knowledge-base/research/type_catalog/README.md) contains 2,937 regional type registrations and 2,848 startup slots. The [system tests](../knowledge-base/research/system_instances/README.md) record 103 returns in 189 attempts. A registration, an allocation request, a first write and a completed return each answer a different question. Extra method starts stay in [their own list](../knowledge-base/regional/type-peers.tsv).

The [original calls](../knowledge-base/functions/README.md) and the [new program walk](../knowledge-base/functions/paths/counts.json) coexist. The latter reports 199,151 direct sites, including 1,824 additional sites, 27 recovered calls and seven corrected targets. Its 197,293 unchanged calls plus those three categories give the full total. It also records 12,396 register transfers, 3,380 dispatch observations and 15,762 inter-range jumps separately. Follow the [434 review rows](../knowledge-base/functions/flow-review.tsv) to see why a site was accepted, reinterpreted or left without a safe destination.

## Structures, resources and compatibility

The [owner directory](../knowledge-base/objects/registry.tsv) covers 1,422 views. Of these, 1,024 include at least one confirmed field. Several views can describe different phases of a single allocation. The 34 grade A object records above use the earlier, narrower unit. We have no defensible count of fully recovered C++ types. Of 4,606 confirmed fields, 4,595 have a measured width, 4,584 have both an exact offset and a measured width, and 3,685 list a native reader or writer. Consult the [field guide](../knowledge-base/objects/fields.md) before applying one of the 26,952 links.

The [format directory](../knowledge-base/formats/README.md) separates native files from private mod formats. Its 275 regional class observations, 292 native file or memory rows and 70 extension rows overlap. A filename suffix by itself is insufficient to establish a format. See the [guild editing guide](../knowledge-base/research/extensions/guild-editor.md) for identity, capacity, projection, validation, migration and recovery. The stock limits of 50 temporary and ten registered quests differ from the expanded limits of 100 and 30. Use disposable synthetic fixtures for editor tests.

## Monster decisions, damage and graphics

All [27 table reviews](../knowledge-base/data-tables/review.tsv) are tied to their original identities. The [eight AI reviews](../knowledge-base/research/reviews/relations.md) explain corrections to overlapping call lists. The remaining 19 cover [damage](../knowledge-base/research/reviews/numbers.md) and [drawing](../knowledge-base/research/reviews/drawing.md). Original rows remain private. The register keeps the old storage label so a reader can see which raw tables were withheld.

Follow [candidate selection](../knowledge-base/research/selection/README.md) into [ecology and area changes](../knowledge-base/research/ecology/README.md). For damage, distinguish [accumulation](../knowledge-base/research/damage/damage-arithmetic.md), health changes and [the number drawn](../knowledge-base/research/damage/plugin-rendering.md). The [sort experiment](../knowledge-base/research/field_checks/sort.md) gives a concrete counterexample to a single depth formula. Two internal paths discard all but four depth bits. The wide path reads a separate signed bias. The local experiment ends at the key store.

## Reproduce or extend

Use the [AI development guide](../AI_DEVELOPMENT_GUIDE.md) or the [human reference](development-environment.md). The [full build](rebuilding.md) includes the [v1.2.8 reconstruction](reproduce-128.md). The self-contained query exports are generated locally. Their payload includes all 26,246 function rows alongside case, type, field, call and resource tables. Keep local inputs and generated products outside this tree.
