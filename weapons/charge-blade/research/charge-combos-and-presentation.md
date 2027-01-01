# Later charge-combo coverage and GP presentation

**Why does a charge sometimes miss the GP?** The game uses different Action IDs for a standing charge and a charge after a sword move, even when both look the same. The old Combined v1 patch recognizes only the standing charge. Later 3GX versions recognize four entries.

The tests below came from the November 2026 GP Circular Effect project on MH4G JPN 1.2. They also explain why a missing ring alone cannot tell you whether the move could block.

## First identified charge combo omission (2026-11-17)

A player reported that some charges had no GP. In v0.0.13 the tester kept the settings the same and compared a charge after a sword attack with a charge from rest. The trace recorded which move ran, the guard flags before and after the call, when the game cleared them and whether it requested an effect or sound.

The table uses hexadecimal values. `F0` is the flag word at offset `0xF0` in the state object. The mask is the set of flags a call asks the game to turn on.

| Route | Held Action / motion | Native request and initial F0 | Actual forwarded mask / F0 | Observation |
|---|---|---|---|---|
| Sword X → held charge | `000A0400 / 056A` | `2 / 1` | `2 / 3` | No GP window. The player saw no ring and heard no cue. |
| Standstill charged slash | `00340400` | `2 / 1` | `2012 / 2013` | One effect and one sound request. The player did not separately report the result of this control. |
| Sword X → X → X (roundslash) | `000D0400 / 056B` | Native GP state establishment | Native `2013` | The native window opened. The effect check skipped this Action. No sound request, visible ring or audible cue. |

The charge trace followed `00040400 / 0567 → 000A0400 / 056A → 00220400 / 056F`. Both held actions' F0 values cleared before the shared release `00220400`. The isolated bit-0x10 state later in an ordinary guard result could not establish an opening for presentation.

Read-only native inspection showed `CA3C08` dispatching cases 0x0A and 0x34, reaching `B0B4CC` at calls `CA3F1C` and `CA50D0`. The common routine set flag 1 then requested 2 from `B56160` at `B0B538`. Both entries therefore reached the same native timing opportunity. The plugin checked only the standing Action, so the chained charge missed its guard window. The roundslash had a different problem. Its native guard window opened correctly but the list of moves that could show the ring omitted that Action.

Version 0.0.14 added `000A0400` to the charge list and `000D0400` to the native ring list. The player saw the ring and a red-shield burst on the chained charge. The recording did not identify the recoil size.

Version 0.0.15 also kept the chained charge on small and medium recoil (substates 3 and 4). It first checked the local player and the active guard window. Replaying the compiled code showed the problem in 0.0.14 and the fix in 0.0.15. Each recoil size still needed a separate in-game check.

## Broader entry audit (2026-11-21)

A later report described a missed GP and ring when charging after a roundslash. Reading the game's transition table revealed two more ways to enter the same charge.

| Entry | Representative predecessor | Evidence |
|---|---|---|
| `00350400` | Sword slash family `02/18/1E/2B`, motion `0568`. The second sword X used `02`. | Native transition records `0102BCF2`, `0102C93C` |
| `00380400` | Stock roundslash family `0D/12/25/39/3A/3D/40/4C` and the motion `0578` family `41/42/43/48/49` | Native transition records `0102CA44`, `0102CB4C`, `0102CC96`, `0102CD9E` |

The remaining shared hold `000A0400` is selected after the first sword slash `04/0567` by row `0102BE68`. In the common Charge Blade dispatch at `CA7FC8`, all four entries `0A/34/35/38` select their own small discriminator for `CAA958`. The rows at `0102B534/554/574/594` converge on motion `056A`, with phase zero reaching `CAA9D8 → B0B4CC → B56160`. They request mask 2 after flag 1.

Replays of the compiled ARM code in v0.0.36 and v0.0.40 showed that both changed only `0x0A` and `0x34`. They passed on the original mask for `0x35` and `0x38`. Each build ran 32 entry cases (four moves × four settings × two initial flags) plus four prepared transitions. All four moves reset correctly. The list of allowed moves was incomplete.

The updated shared classifier in the later v0.0.45 source covers all four held-charge Actions. Release paths `00220400`, `00330400` and `00360400` remain outside the charge family. The shared result path checks an active `0x2010` window for non-standstill hold Actions before suppressing small/medium results or submitting a red-shield burst. This extra check guards chained results that can enter the same native setter for other reasons.

The November 22 check found that the installed plugin was based on v0.0.36. That explained the missing `0x35` and `0x38` routes. The newer v0.0.45 package passed offline tests for those entries and their guard results.

**What remains open.** The JPN traces and replays explain the missing entries. They do not cover every new input, shield state and recoil size in play. Each regional plugin still needs its own gameplay tests.

## Shared GP mechanics versus presentation

The [plugin](../shared/src/charge_blade_gp.cpp) keeps these [three flags](../shared/src/gp_circular_policy.hpp) in its local GP settings mask. The values below are masks. The [saved settings file](../../../qol/settings/README.md) has its own layout.

| Mode | Mask value | Effect on gameplay or display |
|---|---|---|
| Fast morph slash GP | `0x01` | Opens a GP during fast morph. A qualifying red-shield block can trigger a burst. |
| Charged slash GP | `0x02` | Opens a GP during a held charge and handles the result of a block. |
| GP Circular Effect | `0x04` | Allows a ring and cue when the game or plugin opens a recognized guard window. |

The common mask logic runs through [SharedGpWindowPolicy](../../../shared/adapters/src/shared_gp_window.cpp), which calls the local GP policy before replaying the original native instruction. The shared action setter routes gathering/item observers and the Valor replacement policy before GP's result handling. This ownership prevents simultaneous features from installing incompatible hooks on the same site. The fast contact hook remains a GP-owned route. [Shared action setter](../../../shared/adapters/src/shared_action_setter.cpp)

| Family in the current shared policy | Packed Actions |
|---|---|
| Fast | `000B0400`, `001C0400` |
| Charge | `00340400`, `000A0400`, `00350400`, `00380400` |
| Native morph and roundslash presentation | `00060400`, `001B0400`, `000D0400`, `00120400`, `00250400`, `00390400`, `003A0400`, `003D0400`, `00400400`, `004C0400` |

The [gp_circular_policy.hpp](../shared/src/gp_circular_policy.hpp) family function is shared by gameplay admission and presentation. The modifier only expands mask 2 when the corresponding fast or charge GP option is set and the current state qualifies. Native opening detection has another path. `GpNativeWindowReplay` at JPN `00CA78F8` observes an original native helper tail branch to the flag setter with request 0x2000, existing F0 0x13 and an admitted native family under the circular option. It publishes a window sequence before forwarding the native call unchanged. This distinguishes already-native GP timing from the added fast/charge mechanic.

Charge opening publication includes the current player, state object and Action with a sequence protocol. The presentation detector can observe F0 0x2013 with a new sequence (or certain supported rising-edge cases). It scopes pending events to the current player, animation, action and sequence. One opening can request a ring and cue. A block and phial damage require further events.

Later Valor step and shield-saw modes provide their own published guard-window openings recognized by the presentation predicates. The base shared source recognizes explicit step tags `009E0000/009F0000/00A00000` with bit 0x10, and saw tag `00060000` with a matching producer and motion. These flags and owner-specific checks extend presentation independently of the four native charged-slash Actions. The Modernized profile delta removes these Valor-specific presentation checks. See the [profile source map](../shared/README.md) to locate the actual code for a historical build.

## Ring/cue rendering and release boundaries

The GP Circular Effect project tested several ways to draw the ring. Check the result for each step separately. A logged sound request may be inaudible. A visible ring may precede a missed block. A block may occur without a burst.
- Earlier v0.0.10/0.0.14/0.0.16–0.0.17 trials recorded visible ordinary morph and axe-to-sword rings, chained charge ring, repeated fast openings and one cue per recorded opening in specific sessions. The native roundslash sound can mask the cue, so visible confirmation alone leaves the audible result unknown.
- The later regular-Azahar guest submission route replaced reliance on a specially paired host renderer. Its linked packet/replay work qualified specific native submission states and cleanup. Final GPU output, lifetime and frame pacing are additional runtime questions.
- The operator-designated standalone official v0.0.45 includes the four charged entries, Shared Adapter and a V834 effect/audio resource. The operator's smooth ring and phial-overlap observation came from an earlier combat comparison image. The newly assembled official standalone image received offline module, command-list and parser validation.
- Standalone v0.0.46 is a subsequent performance candidate (2026-12-19 UTC). It transfers optimizations originated for Valor test.116, with matching synthetic command outputs and fewer executed instructions in fixed model-draw and submit callback cases. Direct standalone gameplay and frame-time comparison remained pending. Actual FPS, physical hardware visibility and mixer levels are open.

The [3GX source guide](../shared/README.md) shows which code each pack uses. Weapon resources and raw recordings stay private. A successful rebuild checks the files. To confirm the ring, sound and block, test that title and device in play.

**Sources**

GP Circular Effect project, `current_state.md` entries 2026-11-17 combo collector and native store readback, 2026-11-18 v0.0.14/0.0.15 tests, 2026-11-21 charge entry audit, and 2026-12-19 v0.0.46 source. See `analysis/gp-ring-EV006/unified-3gx-gp-release-v045-20261121/README.md` and `analysis/gp-ring-EV006/unified-3gx-gp-optimization-v046-20261219/README.md`. Legacy GP project's 2026-11-17 `current_state.md` entry records the original standstill-only exclusion. The unified framework's 2026-11-22 loading check records the old-plugin identity during the later report.
