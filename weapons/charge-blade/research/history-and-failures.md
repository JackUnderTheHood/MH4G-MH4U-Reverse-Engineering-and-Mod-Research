# Experiments and development history

Two experiments explain most of the changes to these patches. Fast Morph v4 found a way to keep the original move and still block. Charged Double Slash had to open the Guard Point (GP) **while holding the charge**, then handle recoil without always ending the move.

## How Fast Morph changed from v3 to v4

The first working release used the existing ordinary morph's logical `0x592` context during the native fast motion `0x583`. That required five hooks, a 640-byte executable overlay, state ownership around the identity substitution and recovery at exit. V3 completed the feature loop for both input branches in the three regions, including native-looking fast animation, repeated use, burst and follow-ups.

On August 13 the player and investigator alternated between two setups. Both blocked the hit, but only one triggered a burst.

| Condition | Fast identity/context | Guard outcome | Red-shield burst |
|---|---|---|---|
| A | Formal v3 overlay | Accepted | Observed |
| B | Native fast identity with the initial guard-bit experiment | Accepted | Absent |

They compared short runs with the same recoil size and discarded attempts where an earlier test patch was still active. They then checked which parts of the game ran during a burst.

- A generic equality getter `AEE770` could compare motion IDs, but none of the recovered live-relevant call sites requested `0x592`. Its mid-function logger at `AEE784` hung/crashed the session. The generic getter route was deprioritized, and the unsafe mid-function logger was retired.
- A targeted wrapper counted the original `CA9154` call edges at `CA9DE0` and `CAB178`. No-contact smoke and two independent A-condition red-shield GP burst samples all yielded zero counts at both edges. Those edges were unnecessary for these bursts. Earlier results from injecting `CA9154` after generic guard resolution were likewise negative for sufficiency.
- Progressive caller partitioning found two behaviorally important groups of getter consumers in the formal v3 path. Temporarily returning the fast identity to either group removed GP or burst respectively. The reverse construction, starting from native fast identity and returning the old logical identity only to those groups, preserved animation but failed to create the GP. The initial branch and timing paths were different.
- Logging calls to `B56160` revealed when to add the two guard flags. The code checked the player, Action, requested mask and previous F0. Reversible tests showed that `0x10` allows a block and `0x2000` adjusts recoil. The team also traced the `0x02` burst request through collision to the HP update.

The first archive labeled v4 retained v3's machine code with revised documentation. The user rejected it and it was withdrawn as `WITHDRAWN_NOT_TRUE_V4`. This is a historical artifact, distinct from the final v4 two-hook native-timing implementation. Final v4 uses a 264-byte cave, preserves fast identity and requests the phial burst only on qualified contact under red shield.

**Sources**

[original v3 snapshot](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/tree/fcd3fec913516b0226f9b0bb966c78e909d6615a) · [v4 research history](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/docs/RESEARCH_HISTORY.md) · original `current_state.md` (2026-08-13 to 08-15).

## Why the GP has to open before release

The idea came from the Adept-style charge guard in later games. The implementation used the timing observed in MH4G. In three attempts with no incoming hit, every hold used the same Action even though the release changed.

| Input | Shared held Action | Release Action | Native mask sequence at hold |
|---|---|---|---|
| Very short hold, then release | `00340400` | `00330400` | `20000000 → 1 → 2`, prior F0 for mask 2 = 1 |
| Moderate hold, manual release | `00340400` | `00220400` | Same |
| Long hold, automatic release | `00340400` | `00330400` | Same |

In the automatic-release branch, before the release's request 1 and request 2, F0 was `20000000` and `20000001` respectively. That difference reinforces the need for the exact pre-call flag and Action condition. A release-only patch would also miss the time when the shield is physically in front.

| Candidate | Change | Evidence and conclusion |
|---|---|---|
| RC1 | Add GP mask to `00220400`, the moderate release | The animation looked normal and the hook ran once on release. Repeated attacks during the hold went unblocked. Release was too late. |
| RC2 | Change opening Action to `00340400` | Holding and releasing worked normally. The shield could block during the hold, but the block stopped the charge. |
| RC3 | Preserve RC2 and log old Action, context and packed result at `B05538` | Independent small/medium/large contact samples each yielded one result, respectively `00030500`, `00040500`, `00050500`. The context was the actual player's nested action object. Static review located the original F0/F4 reset earlier in the setter, excluding a late result-store suppression as a safe way to keep the action. |
| RC4 | Move suppression to the setter entry `B05488` | On group 5/substates 3–4, early return preserved charge with small/medium recoil. The known medium sample also confirmed release remained possible. Substate 5 took the native interrupt. One single-hit control showed one guard visual and one sound. |
| RC5 | On a red-shield block, set mask `0x02` at `state+0x489` | Non-red contacts had no burst. Red contacts still showed no burst. Readback during red shield showed byte `0x02`, establishing a produced request that remained pending, consistent with a skipped consumer when hold was preserved. Code restoration alone left this state byte set. |
| RC6 | Under the same result and timer filters, call `CA92A8` directly | Starting after restoring RC5 and clearing its stale request, no-contact and non-red controls passed. Both small and medium recoil with a red shield produced a burst. The medium sample explicitly counted one. Two red large samples each produced one burst then native large recoil. State+0x489 remained clean. |

RC4 through RC6 kept the same recoil rule. Calling the burst routine directly fixed the pending request while keeping the player, contact and red-shield checks. The RC6 notes do not give an exact count for each small-recoil burst or settle repeated hits.

**One session failed during quest exit.** With GDB still attached, a trap was followed by several segmentation faults after attempts to resume. The resulting state was unreliable. The player had seen earlier instability when changing quest maps with GDB attached. The successful large-recoil tests used a fresh session and attached only after the new quest loaded. That leaves quest exit with GDB attached unresolved.

## Combining the independently tested features

Fast v4 and charge RC6 originally both patched `B56160` and occupied the same 264-byte tail. A direct merge would overwrite one dispatcher. The formal combined version instead uses the 792-byte union of previously validated executable tail regions, one shared check for opening the window and separate handlers for the results.

- A successful fast block at `B05538` sets the game's `0x02` burst request.
- Charge entry-result gate at `B05488` invokes the native submitter when appropriate.

The first built merged archive was runtime-pending. Only the subsequent readback, no-contact smoke, both fast input outcomes, charge recoil/shield-state matrix and restore upgraded it to formal PASS. A JPN release-metadata correction changed its ZIP digest while keeping the IPS and cave unchanged. The final hashes appear in [regional releases](regional-releases.md).

The JPN→USA→EUR ports were verified individually. During EUR acceptance, two climbing crashes were traced to an unrelated cheat that wrote a USA address into a required EUR instruction. Disabling its UI checkbox failed to undo the runtime write. After cold restart without the external cheat, the same GP candidate survived five visits to the previously failing climb and then passed the feature matrix.

**Sources**

Legacy GP `current_state.md` (2026-08-16, RC1–RC6, combined tests and ports) · `reports/build_mh4g_v4_double_charge_slash_gp_v1/validation.txt` · [pinned porting notes](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/docs/PORTING_NOTES.md).

## A separate test during AED recovery

The AED recovery project (2026-08-28 to 08-30, MH4G JPN/localized v1.2) used the native window and contact findings to explore a different action.

Ordinary AED recovery was identified as `002A0400` with primary motion `0x0595`. The per-update observation ran at `00942210`, after the cursor update/boundary handling. An extended 24-position posture altered timing in play and was rejected. The next animation candidate restored the original duration and used a narrower proposed GP window, cursor `[79,89)`, with explicitly owned mask changes so it could clean up at exit.

With no incoming hit, the test recorded ten openings and ten cleanups. No burst was requested and no extra flag remained.

With the cursor frozen at 85, a red-shield block gave one `0x02` request and one burst. The byte at `+0x489` was clear on readback. The same test without a red shield gave neither. Attempts to land a monster attack during the ten positions at normal speed produced no confirmed block. The frozen test cannot establish the result in ordinary play.

This cross-check supports reusing the native burst pipeline on independently mapped actions when the original consumer still runs. The charge branch instead needed the direct submitter because its small/medium result was deliberately suppressed. AED research and IPS integration require their own resource, timing and coexistence evidence.

**Source**

AED recovery animation GP project, `current_state.md` (2026-08-30, freeze contact and natural window findings), `reports/mh4g_v12_aed_gp_window_v7_test.md`, `reports/three_mod_integration_audit_2026-08-30.md`.

## Practical evidence workflow

Check that the recorder was active and that a valid sample actually reached the move before interpreting a zero call count. An animation test with no incoming hit covers only that motion. Record failed tools and sessions separately so they cannot be mistaken for game behavior.

[Original methodology](https://github.com/JackUnderTheHood/MH4G-MH4U-Charge-Blade-Reverse-Engineering/blob/535b1746eabc5b95dbcb76490a8fb0268352c9b9/docs/DEVELOPMENT_METHODOLOGY.md)
