# Native Guard Point mechanics

The game answers several questions in order. Is the move in its guard window? Did the shield block a hit? How strong was the recoil? Was the shield red? Did a phial burst eventually damage the target?

These notes use the MH4G JPN 1.2 build tested in Azahar, including the supported localization. Addresses and packed Action values are hexadecimal. See [regional releases](regional-releases.md) for the corresponding USA and EUR addresses.

## Action identity and native state

In the observed player structures, `player+0x11A8` is the packed Action. The relevant context is at `player+0xE38`, so the same packed Action is available at `context+0x370`. Its group occupies the byte at `+0x371`, with the substate halfword at `+0x372`. The old Action must be sampled before both fields are replaced.

The game writes those two fields one at a time. On one normal fast-morph exit it set the group to 6 while the substate was still 11, briefly showing `000B0600`. The second write set the substate to 25 and the value settled at `00190600`. A trace taken between writes can look like a new move even though the game is still finishing the previous one.

| Packed Action | Observed role |
|---|---|
| `000B0400` | Neutral fast morph |
| `001C0400` | Directional fast morph |
| `00060400`, `001B0400` | Ordinary morph family, including directional ordinary branch |
| `00340400` | Original standstill shield-forward charge |
| `00220400` | Moderately charged release |
| `00330400` | Observed short and automatic release |
| `00030500`, `00040500`, `00050500` | Guard-result transitions for small, medium and large recoil |
| `00040600` | Observed contact failure result |

The JPN directional logger captured `001C0400` as its sole recorded Action during one directional fast morph. Sword X followed by directional normal morph produced `00040400` then `001B0400`. In the old overlay project, normal morph was observed to traverse logical motion IDs `0x592 → 0x583`. The native fast morph was `0x583`. Logical motion identity selects native timing behavior and is distinct from the packed Action and visible animation resources.

In one v3-era timing test, the player confirmed a block and red-shield burst near cursor values 4, 7, 18, 26 and 27. Attempts around 41, 42 and 46 ended in `00040600`. The sample near 39 was the normal transition to axe (`00190600`), so it was excluded. These values give a rough range for that test. They cannot tell us exactly how many frames the v4 window lasts.
**Evidence**

Legacy GP reports `mh4g_directional_action_logger.md` and `mh4g_fast_action_transition_watch_findings_2026-08-10.md`. The original research history describes the final checks on August 13–16, 2026. [Pinned v4 technical report](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/docs/TECHNICAL_ANALYSIS.md)

## Opening the window

`player+0xA29C` points to the relevant state object in this code path. In the native morph model, `CA783C` selects stage and timing behavior from the logical identity. The common helper `B56160` establishes bits in `state+0xF0`, with `B039B0` providing the corresponding clear operation. For native identity `0x592`, stage zero supplies the opening and the natural action-completion predicate (selected by close parameter -1) supplies closing.

For fast morph, native identity `0x583` already invokes the setter. Dynamic logging identified a useful call where requested mask = `0x2` and pre-call F0 = `0x1`. After confirming the local player and one of the two fast Actions, v4 adds `0x2010` to the requested flags. The game combines the result with the existing flags using bitwise OR.

```text
requested = 0x0002
augmented = 0x2012
native F0 after OR = 0x2013
```

The two extra flags let the shield block and adjust the recoil. Combined v1 uses the same check for the standing charge (`00340400`). The original instruction still runs on every path.

The game clears the flags when changing moves. `B05488` copies F0/F4 into F8/FC and clears the working fields before it sets the next Action. A continuous write to F0 could leave the shield active beyond its intended window.
[Standalone ARM builder](../fast-morph-gp/src/ips/build_mh4g_v4_native_fast_gp_phial_burst_rc3.py) · [Combined ARM builder](../charged-double-slash-gp/src/ips/build_mh4g_v4_double_charge_slash_gp_v1.py)

## Blocking a hit and reducing recoil

The game checks the two extra flags at different points.

| Mechanism | Native evidence | Observed effect |
|---|---|---|
| Guard acceptance | `B018A8 → B54EE0`, bit `0x10` tested at `B55074` | Temporarily hiding bit 0x10 suppressed the actual block for both fast GP and held-R guarding. Contact sparks still appeared. Restoring the original call restored both forms of guarding. |
| GP recoil adjustment | `B2804C`, bit `0x2000` checked at `B280E4` | With this bit set the internal recoil score loses 10, bounded below by 1. The bit alone cannot provide guard acceptance. |

`B0E5B0` (called at `B018D0`) uses thresholds 15, 21, 40 and 50 according to the Action. It returns small (0), medium (1) or large (2) recoil. `B23B48` (called at `B378C0`) then uses the score to choose how far the hunter moves. The units are internal to the game.

| Score | Displacement |
| --- | ---: |
| Below 15 | 150 |
| 15–39 | 200 |
| 40 or more | 360 |

We still do not know the meaning of queries 98, 99 and 100 in the score calculation.

Ordinary held-R shielding uses the same bit-0x10 acceptance path. The action whitelist and the separate result filter prevent the v4 fast/charge-specific extensions from applying to unrelated ordinary-guard calls. One held-R contact immediately after a wrapper restore showed a phial-like visual. Repeated controls showed routine guard sparks only, so that single restoration-boundary observation does not establish another burst source.

## Successful contact and red-shield burst

At `B05538` the fast-contact hook can still read the previous Action. It checks that the context belongs to the current player, that the player used a neutral or directional fast morph and that the new result is group 5 with substate 3, 4 or 5.

If the player's red-shield timer at `+0x60` is nonzero, the hook sets `state+0x489 |= 0x02`. That is the second bit when counting from the low end. The original store then runs. A separate trace identified a native producer of this request at `CA895C`. On the JPN fast-contact path, the game processed it as follows.

```text
B3791C → B0E430 (consume and clear mask 0x02) → CA92A8
  → type-3 phial-burst object → embedded active collision
  → BD364C collision registration → BDA990 / BD42B4 entity resolution
  → BCFBEC / 919D0C hit-result submission
  → 909930 result-queue processing → 925128 target-current-HP update
```

This trace connects the request to a collision and a change in HP. A visible effect or a guard flag on its own cannot establish that the burst dealt damage.

## How a block affects a held charge

Preserving the held charge requires interception at the **entry** of `B05488`, before the native reset described above. At this point `r0` identifies the actual player, while `r1` and `r2` carry the incoming group and substate. At the later write `B05538`, the corresponding object is already a nested context and the group/substate are copied into `r9`/`r10`. The result observer confirmed this register and object relationship for all three recoil tiers. Preventing the late write alone risks retaining partially reset state.

The final combined IPS filters `00340400`, group 5 and substates 3 through 5 at the earlier entry. The code checks the red-shield timer as a nonzero raw word before invoking `CA92A8` directly for the current player. Changing the old pending bit proved inadequate for this charge route in RC5. The direct call uses the native effect/collision submitter already validated on the fast path.

| Substate | Result | No red shield | With red shield |
|---|---|---|---|
| 3 | Small recoil. Skip the result Action. | Hold retained, no burst | Native burst, hold retained |
| 4 | Medium recoil. Skip the result Action. | Hold retained, no burst | Native burst, hold retained |
| 5 | Large recoil. Run the native entry. | Charge interrupted, no burst | Native burst, charge interrupted |

For substates 3 and 4, the hook returns the expected state pointer and restores the caller's context. For substate 5, it runs the original function entry and lets the transition continue. Other Actions and results follow the game's own code. See [the later 3GX work](charge-combos-and-presentation.md) for chained charges.

**Limits.** The original JPN RC6 notes counted one burst in the recorded medium and large examples. They confirmed a burst for small recoil without giving an exact count. Repeated contacts in a multi-hit attack and the lifetime of repeated bursts still need testing.

**Evidence**

Original GP project `reports/mh4g_v4_gp_core_mechanism_closed.md`, `current_state.md` (charged-slash RC1–RC6, 2026-08-16), and `reports/build_mh4g_v4_double_charge_slash_gp_v1/validation.txt`.
