# Native guard window, contact and recoil

## Objects and transition order

In MH4G JPN v1.2 the native player-root slot is `0106C3F4`. The action context is embedded at `player+E38`, so the word at `context+370` equals the packed Action at `player+11A8`. The state object used by the guard helpers is obtained from `player+A29C`. A separate pointer at `player+E30` supplies the action-stage object. This distinction matters when observing or intercepting the setter.

| Structure | Offset | Meaning |
| --- | --- | --- |
| Player | `+11A8` | Packed Action, used before a result transition |
| Context | `+371` | Group byte |
| Context | `+372` | Substate halfword |
| State | `+F0` / `+F4` | Working mask words |
| State | `+F8` / `+FC` | Saved masks from preceding state establishment |
| State | `+60` | Red-shield timer (nonzero raw value is sufficient for this gate) |
| State | `+489` | Byte carrying pending burst request mask `0x02` |
| State | `+4BF` | Base byte for recoil score calculation |
| Stage object | `+7` | Native GP timing stage |

The native action setter `00B05488` copies F0/F4 to F8/FC, then clears the working words. At its entry, `r0` is the player; `r1` and `r2` hold the requested group and substate. At the interior commit `00B05538`, `r0` is the nested context and `r9`/`r10` hold the result group and substate. The group byte is committed before the substate, so a temporary word can combine elements of two Actions. A naturally ending fast trace observed `000B0600` followed by `00190600`. This was a normal exit well after preparation. A contact trace can also have F0 already cleared while F8 retains the prior active mask. (GS010, GS012, GS017, GS018)

## Native window scheduling

The native timing function `00CA783C` receives a player, logical ID, opening parameter and closing parameter. Its vtable `+84` getter compares the current ID to the requested identity before advancing the stage. At stage zero it checks `00AF31FC` query 6 with the opening parameter, advances the stage and invokes the OR helper `00B56160` for `0x10` and `0x2000`. Stage one invokes query 1 for a non-negative closing threshold or uses `00AF1D90` for a negative sentinel, advances again and clears both flags through `00B039B0`. The positive-selector helper handles F0 and the high-bit selector addresses F4.

The observed native rows at `0102B6D4` and `0102B880` distinguish the two timing forms. The former contains logical `056B`, open 40, close 84. The latter contains `0592`, open 0, close -1. `00AF1D90` forwards to the generic current-action-completion predicate `00AEEBC4`. Close -1 selects this predicate. The former candidate `00B0D3CC` decodes input/derivation masks under an independent query mode. A shared immediate constant there did not establish any F0 reader. (GS019, GS020)

The original fast `0583` Action already requests mask 2 at a useful stage through `00B56160`. The verified v4 policy expands the mask only for the actual player, an admitted fast Action, request 2 and pre-call F0 of 1. The original setter establishes the two additional flags. This preserves the game's native update and reset sequence. The mechanism is reused by the standing charge and later charge-combo extension. (GS015, GS017)

## Distinguishing contact, acceptance and recoil

The project traced mask `0x10` (bit four) to native `00B54EE0`, called from `00B018A8`. The [three-region guard checks](../eligibility/facing.md) separate this flag from action, direction and callback tests. A reversible wrapper hid that flag while the original guard check ran. Both fast GP and held-R guard displayed the normal contact spark, but the attacks got through. Restoring the original call restored accepted guards. This demonstrates a shared acceptance condition and a distinct spark presentation path. It does not establish an angular acceptance threshold for every monster attack. Orientation and actual shield contact were controlled or noted in matched trials. (GS015, GS021)

The independent flag `0x2000` contributes to the output of `00B2804C`. Starting with `state+4BF`, this function applies generic query-based adjustments and then, at `00B280E4`, applies a ten-point reduction with a lower bound of one. This internal score feeds two consumers. The action-specific thresholds 15, 21, 40 and 50 in `00B0E5B0` classify small, medium and large recoil. The separate function `00B23B48` uses the same score to select 150 below 15, 200 for 15–39 and 360 from 40 upward. Generic queries 98–100 remain unnamed. (GS021, GS022)

**Correction to GF049.** These are base stamina costs. [The three-region replay](../movement/stamina.md) follows the negative argument through J12-19765 to the current stamina write. The old displacement interpretation is withdrawn. Use GF048 for reaction class and VF087 for the separate morph decision.

The accepted guard results exposed to the tested weapon-specific hooks are group 5, substates 3, 4 and 5. In the native result writer these produce packed `00030500`, `00040500`, `00050500`. An observed failed-contact result was `00040600`; the ordinary fast exit `00190600` has a distinct role. The exact old Action, new result, local object and guard-window membership are important discriminators. (GS010, GS017)

## Narrowing early state and hitbox hypotheses

Earlier phase-matched and contact-matched snapshots were designed to compare known guard acceptance with and without a burst. An early red-shield pair used different monster attacks and facing angles, so position and matrix changes dominated. The later controlled native ordinary-GP pair kept the encounter and outcome constant while switching the red shield. Two reproducible discrete differences at `context+36E` and `state+A4C` coincided with red-shield guarding but were also present in successful experimental fast guards without bursts. They were insufficient to identify the burst source. (GS001, GS023)

The initial normal/fast snapshot comparison suggested different collision-query inputs at `context+470`. Contact had already overwritten that field in two attempted tests even though the previous Action was still visible. In a clean no-contact observation, idle and fast animation had the same first field. A strict paired active-state comparison also found equality. The original value difference was an uncontrolled cache or environment effect, and the proposed fixed-field copy was withdrawn. Static inspection nevertheless showed that `00B0A28C` routes the two context substructures at `+470` and `+680` into the general collision query through `00B1A3D8`. (GS024, GS025)

Two further active-state differences, `state+48C` and byte `state+35D`, survived paired comparison. Changing each individually preserved fast animation and accepted guarding, while burst remained absent in both cases. Another record at `state+3D8` selected adjacent `0x50`-byte structures with different float parameters. This is consistent with animation, spatial or collision-range data, and no unique burst callback was established. Native attack registration records of `0x28` bytes also supplied fixed attack parameters. Copying the ordinary attack registration tuple into the fast route did not reconstruct a burst. An attack-definition difference therefore required a demonstrated connection to the missing successful-contact side effect. (GS025, GS026, GS027)

The resource query at `context+470` and the general attack/collision record describe collision-related structures, without a complete measured visual shield hitbox or direction-angle map. No contact spark or successful registration alone proves native burst damage. The independent type-3 active-collision path is documented in the [next study](phial-burst.md).
