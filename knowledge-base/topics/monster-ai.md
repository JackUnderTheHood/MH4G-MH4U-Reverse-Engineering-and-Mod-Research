# Monster AI, action, target and lifecycle research

Topic ID `kb.topic.monster-ai`. [Functions](../indexes/functions.tsv) · [Objects](../indexes/objects.tsv) · [Fields](../indexes/fields.tsv) · [Evidence](../indexes/evidence.tsv)

The October research focused on MH4G JPN v1.2, including the localized build. The team checked the program and its index on October 23 and 24. The October 24 results come from reading code offline.

**The game can accept an action without landing a hit.** The research distinguishes the request, acceptance, notification, execution and contact. It also traces two values used around a target selector. What those values mean for monster behavior is still unknown.

## What we know

| Research area | Current evidence |
| --- | --- |
| Roster, factory and lifecycle | **A** for selected construction, publication, structural removal and generation boundaries. **U** for the universal cause of death or capture. |
| Script programs and opcode lengths | **A** for the captured indexed scope. **U** for complete per-species owning resources and the meaning of unconfirmed commands. |
| Action acceptance | **A** for selected storage and request/acceptance paths. Accepted action, virtual notification, species execution and an actual hit are separate events. |
| Departure and ecology | **A** for the bounded raw decision structure, **B/U** for resource-backed gameplay labels. |
| Targets and candidates | **A** for selected writers, branch conditions and caller-specific pointer/value paths. Target semantics, general aggro behavior and actor labels remain U. |
| HP and reactions | **A** for helper and pre-tail phase structure. Universal post-reaction HP and owner attribution remain U. |

**Evidence**

`EV-KB-MAI-FACTORY-002`, `EV-KB-MAI-NATIVE-003`, `EV-KB-MAI-SCRIPT-004`, `EV-KB-MAI-ECOLOGY-007`, `EV-KB-MAI-LIFECYCLE-CLOSURE-016`, `EV-KB-MAI-HP-CLOSURE-015`, `EV-KB-MAI-TARGET-CLOSURE-017`.

**Lookup IDs**

`mh4.obj.monster_ai_state`, `mh4.obj.monster_manager`, `mh4.fn.ai.action_accept`, `mh4.fn.ai.target_descriptor_normalize`, `mh4.fn.ai.target_descriptor_write`, and `mh4.fn.ai.hp_delta_clamp`.

## October 23 relation correction

The team checked 15,863 entries against the instructions in the game. It found 15,328 calls, 530 conditional branches and 5 unknowns. Of the 533 rows previously marked as ambiguous branches, 530 were branches and 3 stayed at U. Two calls encoded a destination different from the symbolic name in the index. The record keeps both so readers can check the correction.

This changes how to follow the calls. It does not settle the arguments or gameplay meaning of each function. The pointer review found two different output locations. One belonged to a type-specific normalizer. A second caller used storage relative to its stack frame. We infer that the second caller reads the supplied results (B). The descriptor bytes, full set of values, atomicity, target owner, connection to a candidate field and behavior during play remain U.

**Evidence**

`EV-KB-MAI-RELATION-TYPES-022`, `EV-KB-MAI-CHAIN-TRANSFER-023`, `EV-KB-MAI-CANDIDATE-RESULT-DESCRIPTOR-024`, `EV-KB-MAI-CANDIDATE-OUTPUT-POINTERS-025`.

## October 24 standalone follow-ups

Two independent follow-up reports postdate the original 309-row evidence index. They appear as supplemental entries here, retaining their original IDs.

### Two values reach the same call by different paths

At `0x00938DC4`, the caller passes two values toward `0x009003F4`. The following transfers are confirmed (A) for the path we traced.

| Source | Where it goes | What remains unknown |
| --- | --- | --- |
| A byte read at offset `+0x3E0` | The caller compares it. The byte is still in `r3` when the target function starts. | Whether the target uses the incoming `r3` and what it means. |
| The value in `r10` | The caller writes it to outgoing stack slot zero. The target reads that slot into `r4`. | The value on other paths and its gameplay role. |

On the branch that skips all five intervening calls, `r10` stays zero. The pointer the caller loads comes from the same owner field as the target's S base. This finding applies to that branch only.

**A · Calls and registers.** The first two direct calls can form a repeated pair. Three checked function bodies preserved the selected registers. The last two direct calls occur on an exit path with a high counter. The team checked specific register restores and where direct calls return.

**A · Correction.** The second caller at `0x006BFD64` calls `0x009003F4` directly with a branch-and-link instruction. The earlier claim about a different destination was wrong. The team did not trace the selector input at that second caller.

**U · Open questions.** Nested calls may have other effects. We still need to check whether the indirect path can re-enter the code, how the descriptor is used and what either value means in the game.

**Evidence**

`EV-KB-MAI-SELECTOR-CALLER-938DC4-20261024`, `EV-KB-MAI-SELECTOR-CALLEE-PRESERVATION-938DC4-20261024`.

## Reproduce the reasoning and preserve counterexamples

1. Select one exact build, one bounded caller and an explicit path. Check encoded edge type independently of an indexed relation label.
2. Record the source register, stack frame, callee read and branch gate as separate dependencies. Check what the selected functions actually do to the registers. A generic calling convention alone cannot settle this.
3. If continuing the October 24 question offline, limit the work to a finite chosen indirect case set or explicit nested register-effect targets, using no larger than 4 KiB per window. Preserve U at the next ambiguous boundary.
4. Keep action acceptance, notification, execution, hit, HP helper completion and later HP writes as ordered, distinct phases.
5. For lifecycle work, confirm actual disappearance or replacement separately from active-state and HP values. A zero-HP corpse can remain present, capture can occur above zero HP and quest cleanup can remove an object without death.

The original reports record two mistakes in how the research was done. A backup on October 23 read restricted generated indexes. Later work excluded them. On October 24 an early search looked up more paths and metadata than the task required. The researchers then narrowed the scope. This public index uses the maintained research cards and permitted summaries.

**Sources**

Original Monster AI work orders, October 23 exact-image relation and pointer audits, and the two October 24 standalone follow-up reports.
