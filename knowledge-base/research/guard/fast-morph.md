# Fast Morph Slash GP

## Input and move identity

The target was the sword-to-axe fast morph in MH4G JPN v1.2. Earlier research preserved the packed fast Action and its visible animation while experimentally adding a shield window. The directional branch has its own entry and visual forward movement. The attack family is therefore selected by more than the button combination alone. The player's prior sword input and stick position matter.

| Input observation | Neutral | Directional |
| --- | --- | --- |
| Fast morph from a guard-ready state, including holding R before X | `000B0400` | `001C0400` |
| Ordinary morph after a sword slash | `00060400` | `001B0400` |

JPN observations captured a single directional fast entry and a separate sequence of sword Action `00040400` followed by directional ordinary morph `001B0400`. In the v2 overlay model, neutral fast used the entry at `00CA82EC` and the directional fast branch bypassed it. The latter omission explained recurring reports of a fast morph that could not block. Directional entry `00CA830C` became the fifth hook of v3. Attack contact still depends on timing and the shield's orientation relative to the attack. An individual failed input followed by an axe-mode pose cannot identify which condition failed. (GS001, GS002, GS003)

The packed Action is distinct from logical motion. The native ordinary morph prefix was observed as `0592 → 0583`; the native fast route used `0583`. The ordinary family supplies its own preparatory logic and the longer forward animation identity sequence. The project confirmed that logical identity can be preserved even while a different visual resource is submitted. This observation made the original overlay feasible and later motivated the native-identity implementation. (GS004, GS005)

## First masked-state prototype

The first successful prototype intervened only for the local player's neutral fast Action and initial flag word `state+F0 = 3`. The results separated two state contributions even before the consuming functions were found.

| Flags during fast morph | Reported outcome |
| --- | --- |
| `0x3` | Native fast animation, ordinary hit acceptance |
| `0x13` | Guard acceptance, no red-shield burst |
| `0x2003` | Guard-performance bit alone, attack still gets through |
| `0x2013` | Guard acceptance and improved recoil, no red-shield burst |
| Original ordinary morph with `0x2013` | Guard acceptance, improved recoil and a red-shield burst |

This is the early experimental Gateshark state-write approach. It demonstrated the insufficiency of the combined F0 bits for burst creation. Results were compared to ordinary guarding and ordinary morph. A raw change in the eventual result Action could accompany an improvement in recoil, but the result identifier by itself could not establish the cause. (GS006)

## Motion resource and state lifetime

Native `00941334` saves the logical motion ID at layer `+0x4`; the main layer starts at `player+0x240`. It then resolves the associated resource through a bank arranged as a pointer table. `AF1A10` reads the main logical ID from `player+0x244`. The bank lookup and the logical write are distinct operations. During the first animation experiments, controlling the fast action's mode and forcing a resource mapping gave a visible fast strike with the ordinary GP logic and red-shield burst. It also exposed the following lifecycle faults. (GS005, GS007, GS008)

- Substituting a mode or descriptor gate alone failed to supply the full GP and burst chain. Ordinary-looking preparation, fast-looking completion and attack-event submission were independently involved.
- Omitting early `0592` submission removed the accepted GP. Substituting null resources for either of the two phases was also ineffective. Skipping or combining the second submission could lose the axe slam, sound and derivation, or leave a replay of the axe slam. Changing the root resource alone caused duplicate motion.
- A globally shared positive resource alias was capable of providing fast visuals and a burst, but also altered ordinary morph animations. Restricting the alias to one invocation was too short because the resource continued to be consumed after the call. A scope based on one follow-up site missed the upward axe-swing branch.
- The more durable overlay restored the original resource as the native wrapper detected a motion exit. It still needed explicit handling of a marker surviving the GP → axe slam → roundslash sequence.

The eventual v6 overlay state machine was the runtime foundation of formal v2 and v3. Under a controlled sample, a normal fast entry consumed `0592 → 0583`. The problematic GP follow-up consumed `0592 → 0592 → 0583 → 0579 → 056B`, leaving five private words `1,0,0,0,0`. An ordinary morph from this dormant marker began `0567 → 0592` and received the wrong fast resource. Cleaning on every motion other than `0583` was too aggressive because a valid fast prefix starts with `0592`. V6 allowed that prefix, used the otherwise inactive saved-length word for a stage value, and restored the five-word state on a disallowed prefix. When the overlay became active, ownership of the saved-length word returned to its resource-lifetime role. This made the two uses mutually exclusive. (GS007)

Fresh no-contact fast and ordinary morph tests, a six-GP mixed sequence, two strictly consecutive same-animation red-shield GPs, the GP → axe slam → roundslash chain, a natural dormant-to-ordinary transition, and a GP-to-AED derivation all passed in the recorded Japanese tests. The six-GP test did not record every burst individually. V3 added the directional entry to this already exercised lifetime logic. Later long play observations confirmed direction-specific animations and principal derivations. (GS003, GS007)

## Measuring the old overlay's guard window

An ordinary morph control bracketed positive acceptance at internal position 32.5 and negative at 33.0. The team initially considered narrowing fast morph to a 25-position window, but neither the ordinary threshold nor a change in animation duration identified a working fast close instruction. Early probes of `00B0BE5C` did not execute on a natural fast exit, and the shared low-bit update helper near `00B0B4CC` repeatedly wrote unrelated bits. Stopping on every write flooded the watchpoint. A timing sample created by editing the cursor was subsequently disqualified. Moving a clock value cannot guarantee that all intervening native updates and state predicates ran. (GS009, GS001)

The bounded natural-contact method used the old packed Action before the result stores at `00B05538`, together with the target group/substate and an operator-confirmed contact outcome. Examples of qualifying positive results occurred at approximately 4.00, 7.01, 18.00, 26.01 and 27.00. Early negative samples occurred at approximately 41.00, 42.00 and 46.00. A position-39 stop led to `00190600`, ordinary exit to axe, and was excluded from the negative-contact class. A later bounded logger narrowed the observed interval to 27 positive and approximately 30.006 negative, with 28–29 unresolved. A 25-position shortening change was consequently not shipped. The result is for v3, and gives no exact v4 window length or direction-dependent boundary. (GS009, GS010, GS011)

## Isolating the logical ID from the guard and burst

The v4 investigation alternated formal v3 A, which had GP and burst, and older experimental B, which had GP without burst. Four matched, neutral, red-shield, small-recoil contacts had the same old Action, result Action, recorded layer flags, saved F0 and motion bookkeeping. Their main logical IDs differed (`0592` for A, `0583` for B). Late substitution of `0592` in B right before committing the action did not restore the burst in two valid samples. This suggested a preparation-stage or earlier identity consumer. (GS012)

The next probes changed only the ID returned by `AF1A10` while the formal A retained the real `0592` slot and resource lifetime. Caller grouping narrowed to these two original call edges.

| Getter callers allowed to see `0592` | Observations |
| --- | --- |
| `00CA7864` alone | Four accepted GPs, zero bursts; small and medium recoil both occurred. |
| `00CA8914` alone | Two failed contacts, and neither reached this caller. |
| Both callers | Three accepted GPs and three observed bursts. |

This is a causal result within the already-active v3 route. The two callers are ordered consumers of logical identity in that route. An attempted single-hook v4 RC1 reversed the alias logic on the original fast `0583` path, leaving true `0583` in place and returning `0592` only to these callers. Its no-contact neutral and directional animations played normally; the first actual contact failed to guard. Static symmetry therefore did not produce equivalent caller timing. (GS013, GS014)

## Final native-timing implementation

The final v4 identifies the original fast Action, local player, requested mask 2 and prior F0 value 1 at the common native mask helper `00B56160`. It augments that one request to `0x2012`. The original helper forms `F0 = 0x2013`. The second hook at `00B05538` admits successful fast-morph guard results and the actual player's red-shield timer, then requests the native burst through `state+489` mask 2. Exact native contact and recoil consumers are documented in [guard contact](guard-contact.md) and the [phial burst study](phial-burst.md).

Both original fast branches retain their native motion identity, separate directional animation, original follow-ups and normal resource lifetime. The release needs two hooks and a 264-byte cave. This is the standalone August 16 v4 release, distinct from the historical withdrawn documentation repack containing v3's same five-hook bytes. Region and physical-hardware qualification are recorded in [regional builds](regional-and-abi.md). (GS014, GS015, GS016)
