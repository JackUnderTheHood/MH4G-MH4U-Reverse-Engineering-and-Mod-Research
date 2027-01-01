# Damage resolution and HP attribution

Topic ID `kb.topic.damage-resolution`. [Functions](../indexes/functions.tsv) · [Objects](../indexes/objects.tsv) · [Events](../indexes/events.tsv) · [Evidence](../indexes/evidence.tsv)

## Why can a damage number differ from the HP lost?

An attack can contribute more damage than the monster has HP left. Several hits can also reach a single HP update. In one [recorded example](../../combat/damage-display/shared/README.md), the contribution was 62 and the monster lost its remaining 18 HP. To say how much HP a specific hit removed, follow both records.

- **A · Japanese damage path.** The resolver passes the positive amount to an integer accumulator. The game updates HP later. The three regional addresses belong to `mh4.fn.combat.damage_accumulate`. The whole function is graded B because its full interface and target layout remain uncertain. A proposed final submitter, `mh4.fn.combat.final_damage_submit`, remains at C (`EV-SOL-P1-FINAL-001`).
- **B · Which hit contributed?** The attacker, temporary hit record and target's running total can each remain valid for a different length of time. A single contact can create several events, and the game can add them together (`EV-WIN-DMG-001`, `EV-WIN-DMG-002`, `EV-WIN-DMG-003`).
- **A · Monster HP.** In the calls we checked, the game reads the old HP, requests a change and limits the result. Later code may write HP again. We still cannot identify one final HP event that explains every hit and reaction (`EV-KB-MAI-HP-CLOSURE-015`).
- **X · Earlier interpretation.** We once thought JPN `0x00919598` identified the attacker and submitted the final damage or wrote current HP directly. The trace showed it accumulating damage. The HP update came later (`EV-SOL-P1-FINAL-001`).

## Source attribution and unresolved areas

Record the raw damage, displayed number, requested HP change, HP at the end of the helper and HP after the reaction separately. Track which attack supplied each value. An older record may still be in the target's memory. Blood can indicate a hit position or body part. It cannot identify which attack caused the loss or how much HP was lost.

In one counterexample, a helper reached zero HP and the surrounding code later requested one HP. Multiple hits can also share an update. An object at the same address can represent a new instance. Check the order and identity of the records before linking them.

In the other regions, we still do not know exactly where the game sends the final positive amount or how it identifies the attack (U). The native CRO and CTRPF/3GX displays have separate implementations and test histories. See [shared research](../../combat/damage-display/shared/README.md), [native CRO](../../combat/damage-display/native-cro/README.md), and [CTRPF/3GX](../../combat/damage-display/plugin-3gx/README.md).

## Reproduce the reasoning

1. Locate `mh4.obj.damage_submission`, the accumulator and the logical final submitter in the public catalog.
2. Record the game build, the specific instance of the object and what caused each event. Check the examples above before assuming an HP value is final.
3. For a future read-only test, isolate one damage source. Follow its contribution, the running total and the helper result in order. Keep later HP writes as separate records.
4. Check the attack identifier and every later HP write before treating the result as final. Leave ambiguous matches at U.

**Sources**

Phase 2 bounded final-amount and constructor conclusions, contribution-ledger evidence, and Monster AI work order MAI-W04.
