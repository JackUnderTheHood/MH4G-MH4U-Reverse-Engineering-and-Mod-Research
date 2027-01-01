# Phase 3 open evidence and next checks

Use this list with the [case register](../knowledge-base/development/cases.tsv), [earlier questions](research-gaps.md) and [current counts](phase3-migration.md). A reproducible difference in a released build is worth retaining even if its frequency in play is unknown. The historical builds remain unchanged.

## Five open development cases

| Case | What we can reproduce | What would settle the next question |
| --- | --- | --- |
| [GP ring](../knowledge-base/research/field_checks/sort.md) | One wide key includes signed bias. Two short paths discard high depth bits. | Identify the actual path per layer and compare submission, blend state and matched output with fixed inputs. CPU keys alone cannot explain brightness. |
| [Projectile ownership](../knowledge-base/development/cases.tsv) | A forced miss can send a projectile to a conflicting fallback owner. | Capture an independently identified miss, owner lifetime, selected source and damage event together. Keep the primary result separate. |
| [Western terrain](../knowledge-base/regional/terrain-policy.tsv) | The archived code reads +0xAD4C. Western quest identity uses +0xAD50. Conflicting values produce different decisions. | Establish how often the slots disagree during the relevant transitions. Compare both enable and suppress decisions on identical transitions before evaluating any replacement. |
| [Combination menu](../knowledge-base/research/recipes/README.md) | A forced address can pass the guard at 87 aligned positions beyond the recipe table. | Show whether the caller can supply those positions in an unmodified session. Recheck the last valid row, first invalid row and empty list. |
| [Display outputs](../knowledge-base/research/display/README.md) | A stereo setting can coexist with two slots pointing to one bank. | Compare distinct eye inputs, final output ownership and presentation at fixed resolution. Keep softening and ghosting as separate questions. |

The other 35 cases have 17 bounded resolutions and 18 partial answers. The four [storage and appearance cases](storage-update.md) still need live checks of the counter views, equipment transactions, character recovery and visible material changes. Inspect the specific `verification` and `limits` columns. The 72 findings of kind `unresolved` use a different unit. One case can refer to several findings.

## Japanese names and regional counterparts

- Of 26,246 Japanese entries, 299 have partial evidence and 22,548 still have an unknown purpose. Many have only structural data. A caller count, a field operand or a matching prefix cannot supply the entire operation. Start with a known caller, isolate its arguments and observable side effects, then check the first instruction and all supported exits.
- The [early review](../knowledge-base/research/operations/open-roles.md) stopped at seven withheld names. Later evidence supports J12-11672 through LVF013 and J12-19022 through FAF014. The [current five](../knowledge-base/functions/name-review.tsv) remain withheld. For example, WCF120 isolates a field descriptor within J12-19536. It does not settle every path of the enclosing routine.
- The [named list](../knowledge-base/regional/named-review.tsv) has four C rows. J12-19070 lacks the applicable European interval. J12-24261, J12-24262 and J12-24269 have evidence for type routes without the required US main ARM entry. Find independent evidence for the exact starts, mode and interval before considering an upgrade.
- Three named rows are U. For J12-03654 retain the independent sGameControl observations without extending a reference shift. For J12-23275 and J12-25038 the surveys found sSaveConvert in Japan only. Search for an alternative initialization or save route in each Western image before asserting equivalence or removal.
- Across all starts, 18,489 B and 3,522 C pairs remain inferences. The 837 U rows comprise 813 without a complete pair, five conflicts, five order failures, 13 outside initialized code and one reversed range. The eight [reordered matches](../knowledge-base/regional/cross-reference/summary.json) that did pass have site evidence. Reordering alone establishes nothing.
- Keep the [additional starts](../knowledge-base/regional/type-peers.tsv) outside the Japanese inventory. A shifted address without a listed entry, an accessor family with several candidates or a missing peer needs an independent caller or a precise table path.

## Which calls can we trust?

The original index keeps its 203 disputed call candidates, 92 disputed conditional branches and eight matched sites without both original owners. Use [the later review](../knowledge-base/functions/flow-review.tsv) alongside the [path totals](../knowledge-base/functions/paths/counts.json). The new walk recovers calls and conditionals, identifies register transfers, and distinguishes data, instruction halves and alternate modes. The two ledgers answer different questions. Filter by original reference number to avoid treating a recovered call as a second observation. An unchecked register value or a slot with several runtime owners still needs the producing assignment, lifetime and dispatch context. Do not invent a target for an unreachable instruction.

## Fields, resources and gameplay

- Of 4,606 grade A fields, 11 lack an exact offset and a different 11 lack a width. See the [width questions](../knowledge-base/fields/width-questions.tsv), [conflicting views](../knowledge-base/fields/views.tsv) and [measured limits](../knowledge-base/research/field_checks/sizes.md). Require an independent copy bound, typed access or verified layout before extending a prefix.
- Five of the 70 [regional offset comparisons](../knowledge-base/regional/offsets.tsv) lack at least one regional value. Never copy a Japanese offset into a blank Western cell. A matched entry is a useful place to begin looking.
- Of the 189 [system construction attempts](../knowledge-base/objects/system-creation.tsv), 30 stop on an unmapped read, 29 at a missing service and 27 on a CPU exception. Preserve the exact failure. Evidence for the correct dependency or instruction environment must precede a new attempt. A synthetic return cannot prove the object's in-game lifetime.
- The [format surveys](../knowledge-base/formats/README.md) retain unknown signatures, unverified members and untested lifecycle paths. Use the local region and update overlay to identify the effective file. A load path does not establish an inverse writer. The original rasterization step behind the damage atlas still requires a separately supplied input.
- AI relation tables and earlier call assessments overlap. Selection, score, admitted action, contact, part reaction and HP write are distinct events. Link them only when the same actor, event and lifetime are documented. For the [damage display](../combat/damage-display/README.md), retain both implementations and check the event owner before comparing presentation.

## Validation boundary

The [verification record](verification.md) describes local builds, offline CPU probes, synthetic files and static data checks. The [platform register](../knowledge-base/validation/platforms.tsv) preserves earlier observations. There was no fresh gameplay, hardware or emulator capture. Browser interaction and responsive layouts have not been retested for the current viewer. A new release would require its own scope and distribution review.
