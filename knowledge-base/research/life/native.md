# Native Life selector, chance and recovery

## Locating the equipped honing state

The original localization varied the same weapon through Life, no honing and Life again, then compared that result with an earlier experiment using distinct weapon copies. The repeated family of aligned player fields survived both controls, at `+0x1008`, `+0x7B14` and `+0x8C0C`. The repeated same-record experiment had 28 stable word differences, of which exactly three also passed the independent-copy control. Reverse editing could introduce side effects, so this intersection was a candidate search with a strong control. Four-state observation and the native copy path then established their semantic relationship. (LS057, LS001, LS002)

| High two bits | Honing state |
| --- | --- |
| 0 | None |
| 1 | Attack |
| 2 | Defense |
| 3 | Life |

`FUN_00AF5628` sets the active record owner at `player+0xE30` to the inline object at `player+0xE38`. The active weapon record is 0x1C0 bytes into that object. The honing word is record `+0x10`, which resolves to `player+0x1008`. `FUN_002D1FC0` copies 28 bytes from this record into weapon-model `+0x10D4`. `FUN_00649B64` invokes the copy for two model elements with stride 0x10F8. The word consequently appears at model `+0x10E4`, corresponding in the tested JPN layout to the two additional player fields above.

`FUN_009D7120` synchronizes the high two bits into bits 15–14 of record halfword `+0x12`. Combat can read the compact selector by shifting the halfword right fourteen places. `FUN_002EC9D4` has distinct Attack and Defense behavior with additions of 20 and 60 in its applicable stat calculations. The Life selector bypasses those adjustments. Viewed as floats, the captured Defense and None patterns compare equal as signed zero, which explains the danger of float comparisons. The semantic field is packed integer metadata and can also carry other bits. (LS001, LS002, LS050)

## Native gate order

The Japanese v1.2 resolver at `0x00BCFBEC` owns the complete native Life branch. Near `0x00BD1ADC` the branch first tests the hit/event record and the player/session conditions. It subsequently requires the Life selector, an expired recovery cooldown and a successful random result. (LS002–LS004)

| Stage | Check |
| --- | --- |
| Event ownership/mode | Event byte `+0x66` equals 1 |
| Admission mask | Event word `+0x30` intersects `0x01010021` |
| Player/session | `FUN_00CE7890(player)` returns nonzero and weapon range is allowed |
| Special subtype | Reject the type-2 combination described below |
| Honing | Compact selector equals 3 |
| Cooldown | Weapon-state timer is non-positive |
| Probability | Advanced event seed modulo 100 is less than 30 |

The special subtype exclusion applies when event byte `+0x10` equals 2, the source object from event `+0x0C` has type `+0xFE` equal to 2, and subtype byte `+0xFD` is one of `14`, `15`, `1E`, `23`, `24`, `25`, `26` (hexadecimal). The labels of all seven codes remain unknown. The session helper examines global selection state and active record bytes `+0x30/+0x33`; its full domain semantics are unresolved. The event checks occur before the Life random gate, so a damaging packet can contribute to monster HP without participating in the chance calculation. (LS003, LS010)

## Event RNG and opportunity denominator

The seed is the event halfword at `+0x8A`, consumed at `0x00BD1BB4` and passed to `FUN_002A90FC`. An earlier transcription incorrectly identified the offset as `+0x08`; that field belongs to another hit accumulator. `FUN_00B05488` refreshes a player-owned 16-bit state via `FUN_002ADF20`. `FUN_002A90FC` applies the same transition for the Life decision after event setup copies the seed into the event. Common action-loading callers pass a mode that replaces the entire state. A separate mode can replace only its high byte, preserving the previous low byte. (LS004)

The modulo reduction and threshold accept exactly thirty residue classes. Enumerating the 65,536 possible seed inputs offline gives 19,674 accepted transitions, or 30.0201416%. The functional graph has 17 cycles, with lengths 54, 200 and 5400. Across cycle states the success fraction is approximately 30.016%; individual cycles differ. Shared RNG consumers and the mixed-byte refresh mean the combat opportunities are a sampled sequence with potentially different finite-run distributions. A nominal 30% per eligible roll is supported by the gate and experiment. Exact independent Bernoulli sampling remains unproven. (LS002, LS004)

In a controlled Charge Blade probability trial the cooldown write alone was suppressed to expose each opportunity. A single physical attack was repeated on a restrained target, with misses and phial events excluded and an independently matched gate counter. There were 200 true random checks and 60 native successes, each accompanied by the observed matching effect. That result has a meaningful conditional denominator, unlike counting every visible contact. The counter was restored afterward. (LS006, LS059)

## Cooldown and game time

The timer is the float at `[[player+0xA29C]+0xA28]`, whose reflected name is `mPftWpRcvCoolTimer`. Native success resets it to 1080.0 and sets an associated effect flag. The player update around `0x00B01308` calls `FUN_00AEFE68`, which subtracts the float at `player+0x14` and clamps at zero on expiry. The verified base constructor `FUN_00611320` initializes that delta to 1.0. The native requirement is exactly 1080 accumulated delta units. (LS002, LS003, LS004, LS068)

The global FrameRate object at `0x01037BBC` has a default target rate of 60 at `+0x2C`, actual FPS at `+0x34`, normalized delta at `+0x5C` and global speed at `+0x68`. The timing routine at `0x0062D8C0` uses 1000 divided by the target rate when computing frame wait/delta, then applies delta limits and global speed. The engine model therefore gives a nominal 18 seconds at ordinary speed. Indirect scheduling, pause, global speed and delta changes can affect elapsed time. The archived player loop is indirectly dispatched, so the static timer count alone cannot give unconditional wall-clock duration. (LS005) See [the separate entry test](../timing/frame-step.md) for the correction to the original range label.

Trial5 measured 26.98333 seconds from first visible damage to the first confirmed recovery/effect. That interval begins with damage, so it cannot establish a post-proc cooldown. A later dense-contact Trial9 used 60-fps source-cadence frame review, found five matching visual activations and four adjacent intervals of 19.950, 22.433, 20.267 and 18.500 seconds. The sample supports the nominal 18-second interpretation and contradicts a strict 30-second real-time minimum in the observed conditions. The 49 countable attacks in the clip cannot serve as an eligibility denominator; contact visualizations and RNG admission are independently defined. (LS058, LS007)

## Native healing argument

After the shared resolver obtains an integer hit value `X`, the native success branch converts `0.25 × X + 20` to an integer by truncation. It calls the native HP routine `0x00B5418C` at `0x00BD1C08` with the player and positive argument. The presentation call at `0x00BD1C18` follows, then the cooldown store at `0x00BD1C28`. The coefficient and chance threshold are common across the weapon classes that reach this branch. Earlier weapon-specific resolution can still change the submitted amount and whether the event qualifies. (LS002, LS008, LS046)

Current and maximum hunter HP are signed halfwords at `[[player+0xE30]+0x34C]` and `[[player+0xE30]+0x34E]`. A normal item-driven increase in displayed maximum HP correlated these fields with 150/150. The positive native path adds the recovery and applies the maximum clamp. A single instruction in the historical export at `0x00B54360` differed from the verified runtime and would have misidentified the operation as a load; paused readback established the add. (LS008)

An initial low-damage trial gave a 38-point hunter endpoint increase alongside 15 monster HP loss. The endpoint alone appeared to imply `X=72..75`. Two direct probes refuted that interpretation: isolating X gave 15, and independently capturing the native recovery argument gave 23, the truncation of 23.75. The coefficient 0.25 was verified directly. The remaining 15-point change in the first hunter endpoint was not attributed to a known process. This is why a final HP difference can corroborate a measured argument only when other HP writers are controlled. (LS008, LS009)
