# Weapon Honing: Life

Topic ID `kb.topic.honing-life`. [Functions](../indexes/functions.tsv) · [Fields](../indexes/fields.tsv) · [Evidence](../indexes/evidence.tsv)

## Which hits heal the hunter?

Start with the [gameplay guide](../../equipment/honing-life/README.md). One useful comparison is an active phial attack and a phial burst after a Guard Point. Both can hurt a monster, but only the active attack can trigger Life in the tested v6 patch.

- **A · Original JPN behavior.** The game checks whether a hit qualifies before rolling for recovery. It applies healing and shows the effect in separate steps. The historical native formula, probability, and cooldown differ from the later custom design (`EV-LIFE-STATIC-001`, `EV-LIFE-STATIC-002`).
- **A · Life v6.** Version 6 restores 7.5% of eligible damage. Round down to a whole number, then use a minimum of 1 HP. The cooldown lasts 12 game-time units. The green glow has its own 120-unit timer. Their durations in seconds depend on the game's clock (`EV-LIFE-DYN-002`).
- **A · Hits that can heal.** The tested Charge Blade phial attacks, Gunlance shells and Light Bowgun rapid-fire hits can trigger Life. The code checks who caused the damage and whether the amount is positive. It excludes the tested defensive GP counters (`EV-SOL-P1-GP-001`, `EV-GL-DYN-001`, `EV-LIFE-DYN-001`).
- **A · 3DS fix.** Writing a timer into a code page caused a permission error on a 3DS running Luma3DS. The fix moved the timer to writable data. The author reported successful tests in all three regions (`EV-LUMA-001`, `EV-HW-001`, `EV-HW-USA-001`, `EV-HW-EUR-001`).

**Lookup IDs**

`mh4.fn.honing.native_life_eligibility`, `mh4.fn.honing.native_recovery_apply`, `mh4.fn.honing.life_v6_classifier`, `mh4.fn.honing.life_v6_cooldown_update` and `mh4.field.presentation.timer`.

## Limitations and counterexamples

The source classifier covers its tested families. Unknown producers, complete cross-region resolver layouts, general reentrancy and the Life apply wrapper's strict nested-call stack alignment remain open. The player saw a different effect on the first hit. Resource or shader warm-up is a possible explanation (B) (`EV-BODY-DYN-001`, `EV-SOL-P0-CAVE-001`).

GP damage without healing is expected in the tested release. Early experiments excluded delayed SAED hits. The later code tests for an active phial instead. A successful emulator run also leaves hardware page permissions to their own separate evidence. The presentation timer's active-gated update path establishes no always-running HUD clock.

## Reproduce the evidence

1. Inspect the evidence-index rows and per-region aliases for the native Life entry, apply stage and timer storage.
2. Check which attack caused the hit and whether its resolved damage is positive. Then check the later HP display.
3. Use distinct test classes for physical damage, active phials, a defensive GP counter, hits during and after the cooldown, and producer families that remain unknown.
4. For a new build, require region-specific code and writable-storage identity before transferring implementation assumptions. Record emulator and hardware reports separately.

See [Weapon Honing: Life](../../equipment/honing-life/README.md), [Charge Blade research](charge-blade.md), [Damage resolution](damage-resolution.md) and [Native infrastructure](native-infrastructure.md).

**Sources**

Native Life reports, final v6 release behavior, hardware smoke records, and the Phase 2 completion summary.
