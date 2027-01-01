# Native Life effect, custom glow and calling boundaries

## Recovery and effect dispatch

The health application and appearance dispatch are separate native calls. `0x00BD1C08` invokes the recovery routine. `0x00BD1C18` invokes the presentation routine `0x00B2DB58` with player and two zero arguments. The caller then stores the Life cooldown. A native heal can therefore occur even if appearance setup rejects, or a later visual capture misses the active window. (LS002, LS046)

The original ring presentation was too dense for rapid repeated healing. The first independent-throttle design retained the 12-unit recovery interval while raising the visual interval. A custom body-glow implementation then supplied a separately refreshed duration with no extra native recovery sound. A prototype body material used a verified green color multiplier; later experiments confirmed that the native weapon Life appearance handle could be applied to the hunter body through the correct appearance helper. This eliminated the need to infer the weapon's color from unrelated material vectors. (LS052, LS053, LS056)

## Resource and body lifetime

In the JPN production model, the local actor anchor is `0x0106C3F4`. The body/internal pointer is at `player+0xE30`. Its weapon appearance handle at body `+0x6978` has the observed identity at resource `+0x58`, checked against `0x97974513`. Another copy at body `+0x7A70` served as a consistency check. These are relative field chains whose dynamic targets must be resolved for each actor generation. (LS053, LS046)

Five hunter fields receive the selected handle during the custom effect: `player+0xD80`, `+0x22B8`, `+0x30E0`, `+0x3F08`, and `+0x4D30`. The appearance helper at `0x00B2ECA4` is called with player, 0, 0 after binding. On expiration the old wrapper clears the five and calls the same helper with player, 0, 1 to rebuild ordinary appearance. Adjacent controller slots outside that proven group were left out. Multiple accepted recoveries while the custom timer is active reset its duration; rebinding is deferred until the timer is inactive. (LS053, LS046)

The final standalone duration is 120 delta units, nominally two seconds. The selection followed comparison of two- and three-second presentations while holding recovery cooldown at 12 units. Diagnostic durations of 60 seconds or 10 seconds provided observation windows in earlier work. The selected release uses neither of those long diagnostic durations. The native-presentation variant omits private visual state, leaving native sound and appearance under the game. (LS061, LS047)

## Standalone apply ABI

The later static port audit compared exact regional native callsite windows and the three corresponding final standalone wrappers. Native caller setup passes the player in r0, r1 and r2 initialized to zero, and returns through the native continuation. The wrapper uses r4 for the player and saves r4–r7 plus LR. The 39 executable words have the same bounded structure across builds. Each has a nested regional body-helper call at wrapper offset +0x94 and returns at +0x98. (LS046)

| Path | JPN v1.2 | USA v1.1 | EUR v1.1 |
| --- | --- | --- | --- |
| Native apply/presentation callsite | `0x00BD1C18` | `0x00BEBC40` | `0x00BEBC90` |
| Private wrapper entry | `0x00DCDF10` | `0x00DECF10` | `0x00DECF10` |
| Native body helper | `0x00B2ECA4` | `0x00B45F84` | `0x00B45FD4` |
| Native continuation | `0x00BD1C1C` | `0x00BEBC44` | `0x00BEBC94` |

The JPN resolver prologue saves 52 bytes of core registers and 64 bytes of VFP state, and reserves 140 local bytes. The 256-byte native frame preserves incoming SP modulo 8. Bounded independent Western prologue-to-callsite windows have the same shape, but complete Western source function boundaries remain unknown. The private wrapper then saves 20 bytes. If SP at wrapper entry is 0 modulo 8, SP at the nested body-helper call is 4 modulo 8. If incoming SP is 4 modulo 8, the nested call is aligned. Actual incoming SP parity was not determined by static evidence, so unconditional nested-call AAPCS compliance remains unresolved. The wrapper's common return restores the saved core registers and transfers to native callsite+4. No stable return value is consumed by the immediate continuation; condition flags are not saved. The nested helper's complete ABI is also unresolved. (LS046)

The native timer leaf `0x00AEFE68` expects a delta-bearing object through r0 and a writable float address through r1. For finite inputs, it reads delta at `+0x14`, decrements a positive timer, returns 0 if still active or clamps and returns 1 on expiry. Its bounded volatile effects include r0, s0/s1/s2 and flags. The leaf's confirmed caller context is player-side Life update. Reusing its operation in another scheduler requires a fresh caller/cadence argument. (LS068)

The standalone classifier, visual apply and timer update are separate private entries. Static examination found shared state and an appearance-helper relationship between apply/update. No direct recursion edge was found, while thread serialization, reentrancy, caller alignment, resource generation and sole ownership remain partial. (LS046)

## Hardware failure and correction

A real 3DS running Luma produced an ARM11 permission-page data abort on its first eligible hit. The faulting program address fell inside the private apply implementation. It tried to store the timer in the executable page at `0x00DCDFC8`. Azahar had allowed the write; hardware page protection denied it. This reproduces the platform distinction at the memory-permission boundary. (LS038)

| Region | Old RX timer | Corrected timer | Private pointer literal |
| --- | --- | --- | --- |
| JPN | `0x00DCDFC8` | `0x0106CFFC` | `0x00DCDFD8` |
| USA | `0x00DECFC8` | `0x00EC1FFC` | `0x00DECFD8` |
| EUR | `0x00DECFC8` | `0x00EC1FFC` | `0x00DECFD8` |

The JPN candidate was in a zero-initialized data area with no indexed symbol/reference in its final range. USA and EUR independently checked their own zero-filled static data page and exact references. The matching Western address is supported by two separate checks. The correction changes only the timer pointer literal and leaves the timer storage as runtime data, without a patch record writing its initial value. Release validation checked round-trip IPS records, regional copies and absence of obsolete timer references. (LS038–LS041)

Cold-start Luma gameplay was reported successful in all three regions after the correction. Eligible direct and AED phial attacks healed with the expected later green effect and the former page permission exception did not recur. The first eligible hit reportedly looked different in all three hardware tests. Loading or resource warm-up is a candidate explanation with no confirmed cause. The observation concerns presentation; it supplies no isolated GPU/renderer mechanism or quantitative material equivalence. (LS038–LS041, LS061)
