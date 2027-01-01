# Quality of life research

The v1.3.0 source studies cover [Q23 item storage](08-item-storage.md), [Q24 hunter equipment](09-gear-storage.md) and [Q25 saved sets](10-equipment-sets.md). See [their appearance links](../appearance/linked-sets.md). These component results are separate from earlier package verification.

This research index records the development stages Q1–Q25 for Monster Hunter 4G JPN update 1.2 and Monster Hunter 4 Ultimate USA and EUR update 1.1. It covers the original native boundaries, their guarded mod adapters, failed approaches, the principal tests, and the distinctions among stand-alone releases and later integrations.

## Research reports

| Report | Scope |
| --- | --- |
| [Foundation, native UI, map and climate](01-foundation-map-climate.md) | Q1–Q8 chronology, loader and adapter evolution, settings, map and environmental selectors, regional owner and resource corrections |
| [Gathering, carving and tool admission](02-gathering.md) | Q9 native action dispatch, input lifetime, selection, repeat transactions, tools, rewards, special points and startup fault isolation |
| [Item combination, Wystones and moving items](03-item-flow.md) | Q10–Q11 and Q15 native item transactions, timers, motion, movement, staged HP recovery and effect ownership |
| [Sharpening and sharpness HUD](04-sharpness.md) | Q1–Q2, Q12–Q13 and Q17 sharpness, quest stone, roll cancellation, gauge, clearance and feedback synchronization |
| [Quest board, intros, targeting and rewards](05-quest-ui-target-rewards.md) | Q14, Q16, Q20 and Q21 progression, native intro skip, large-monster targeting and reward transfer |
| [Directional cancel and small-monster departure](06-actions-monster-departure.md) | Q18 and Q19 command semantics, roster and spawn state, native departure recovery and integration variants |
| [Expanded Guild Quests](07-guild-quests.md) | Q22 native list capacity, selection, board projection, save journal, migration, regional hooks and validation through v1.2.8 |

## Data and evidence

- [sources.tsv](sources.tsv) identifies source documents and their exact SHA-256 digests. The identifiers in the reports and findings refer to this register.
- [findings.tsv](findings.tsv) indexes individually reviewed addresses, object fields, hooks, tables, corrections, experiments and unresolved questions. An empty regional address means that no exact mapping is asserted in that row. Hook addresses are native guest instruction sites used by a mod callback. They are distinct from the callback's compiled address.
- Addresses are hexadecimal and refer to the stated game updates. Relative offsets are written against the named object. Runtime allocation addresses are session-specific and are omitted.
- A grade of **A** denotes an exact structural, address, arithmetic or offline replay finding within the stated build. **B** denotes corroborated behavior or a semantic interpretation, often from saved observation and static linkage. **C** marks a candidate or inference whose scope is explicitly limited. **U** is unresolved. **X** records a rejected claim or superseded implementation.

An A-grade offline replay remains an offline replay. Player reports and read-only captures describe only the named game session and build. Platform-specific packages and linked Luma3DS replays do not establish operation on physical hardware. This research was prepared from retained source and verification records; no new game session or console test was conducted.

## Stage and feature inventory

The [stage map](stages.tsv) links the [original Q1–Q21 definitions](../../../qol/features/stages.json) and the later Q22 study to individual findings. `python -B knowledge-base/query.py --stage Q1` selects Q1 exactly. `--list stages` lists all 22 identifiers. A stage can share a native helper with another stage. QF024, QF028–QF035 and QF037 cover shared diagnostics, settings and remaining platform checks. Use `--series qol` to include them.

`--stage Q22 --type hook --limit 31` lists the 31 hook identities in the Guild Quest study. Check [the build comparison](../../regional/README.md) before transferring a passing result to a localized build.

The original numbering includes development infrastructure and an alias as well as player-facing switches. Q1–Q2 introduced and validated full sharpening. Q3 supplies map/tracking/capture, Q4 cold protection and Q5 heat protection. Q6–Q7 reduced static adapter usage and shared the routing. Q8 is a cross-component regression milestone. Q9 adds held-A gathering/carving and tool-free mining and catching. Q10 increases valid combination success, Q11 extends Drive and Q12 adds the quest whetstone and roll cancellation. Q13 is the historical spare-whetstone settings alias. Q14 keeps unlocked Advanced quests listed. Q15 supplies moving item actions, Q16 intro skipping, Q17 the segmented sharpness gauge, Q18 the directional SAED cancel, Q19 small-monster departures, Q20 R3 target selection, Q21 bulk reward transfer, and Q22 expanded Guild Quest lists. (QS001, QS002, QS003, QS054)

The last stand-alone three-region QoL release in these records is 1.1.8. The JPN stand-alone line continued through 1.1.13. Later ports and integrations contain additional features and corrections. The later v1.2.8 integrated release is the source of the finalized Q22 scope. The following reports identify the revision whose behavior each observation supports. (QS020, QS073, QS074)
