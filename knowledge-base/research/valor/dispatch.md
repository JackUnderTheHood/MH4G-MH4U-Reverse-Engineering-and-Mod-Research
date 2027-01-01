# Native dispatch and command selection

## 1. Source identity and action families

The first comparison locked the JPN MH4G v1.2 executable, MHXX main code, W14 CRO and command archives. The source archive scan covered all 116 table positions. Valor contained 747 rows, 704 active, and Guild contained 479 active rows. Masking the dispatcher-control bit for comparison produced 113 Valor action pairs, 94 Guild pairs and 41 Valor-exclusive pairs. The pair count includes different action entries into shared handlers. It is useful for auditing dispatch coverage, and must be refined by subsequent motion and command comparisons when identifying distinct moves. (VS001, VS002)

W14 is a weapon-specific action family. Original MHXX dispatch lies at CRO-relative `+0x146C`; the MH4G JPN weapon dispatch lies at `0x00CA7FC8`. Common MH4G action dispatch at `0x00AFB584` owns separate motions such as evasion. Action group and variant survive the first decoding stage and select weapon-specific descriptors. The test.9 comparison, for example, found the three ED III continuation targets `10:90`, `10:93` and `10:94` shared handlers with high output, slam and sword morph. Native target equivalents had to preserve the entry identity across the common setter. (VS002, VS005, VS016)

The checked implementation first verifies the local actor reference, heap ranges, vtable, body and weapon pointers, and Charge Blade kind 14. The body supplies the packed action and resolved input. The player supplies the current motion, previous and current clocks. The weapon holds the command-table pointer and row-indexed cache. This layout makes it possible to detect both replacement of an entire actor and changes of command context within one actor. (VS014, VS016, VS018)

| Object | Offset | Interpretation |
| --- | --- | --- |
| player | `+0xE30` | body pointer |
| player | `+0xA29C` | weapon pointer |
| player | `+0x244` | active motion ID, u16 |
| player | `+0x28C`, `+0x290` | updated and pre-advance cursors after an ordinary tick, both floats |
| body | `+0x31` | weapon kind, u8 |
| body | `+0x370` | packed action word |
| body | `+0x454` | resolved buttons, unsigned halfword |
| weapon | `+0x100`, `+0x10A` | command-table pointer and indexed cache |

The [clock-order replay](../motion/layers.md) corrects the old labels. Step and fast-morph logic read different members. Check hook timing before changing a threshold. (MCF005–007)

The native addresses for the actor and HUD were separately verified in each title later. In particular, the Western HUD address was once treated as the player slot in earlier host documentation. Regional identity and field pointers are described in [regional qualification](regional.md).

## 2. Command serialization, time and precedence

The native format used for the generated target commands has eleven halfwords per row. The row includes family, action, variant, operation, logical key, parameters, condition and three time fields. The family `0xFF` marks termination. The native evaluation cache is 48 bytes, indexed by row. A zero ending field permits the remainder of the command context. Rows containing end-like clock 999 require an animation-completion case. The overlay swap compares all 22 bytes before transferring an outstanding press to a new row. This prevents an old press acquiring different semantics after Valor expiry or a guarded Hybrid step. (VS001, VS009, VS018)

The test.93 command disposition included 482 input/timing translations, 29 other translated rows, 46 existing native rows, six charge/gated branches, 15 dedicated controllers and 50 Art entries. Separate categories consisted of 24 alternate finisher/load rows, 40 special-action rows, ten source-only object rows, two common status rows and 43 disabled rows. Its independent priority audit looked at 431 rows in 41 ground contexts, and 2,317 overlapping-window pairs. Three reversed pairs occupied disjoint windows. These counts explain why a partial list of named attacks cannot establish command completeness. (VS009)

### Overlapping discharge gestures

The two maintained button reads use a 16-bit value at body `+0x454`. The [native decoder and full snapshot](../buttons/pairs.md) separate a new B edge from the earlier held state. The adjacent halfword is outside this field.

During test.84 revision 2, the source comparison placed the high-output chord ahead of the A chain, with B evade entries below both. The target decoder at `0x00AFF754` returned plain A (`0x02`) with B held, and included independent B flag `0x10` when the two edges resolved together. The previous replacement required exact A and discarded the held-B case. The repaired path masks the independent B flag and still tests whether X participates in the high-output chord. Both phial families and the original target stock evaluator entry were exercised. (VS030)

The corrected selections include ED III at 116 for buffered A after ED II, ED II at 114 for A after ED III, and high output when X+A resolves with B on the tested shared update. B by itself still chooses a step. Earlier admission of B can remove the parent action before A's window, a separate timing case. Recovery `05DF` enters at clock 148, where fresh B or Y may route immediately; without a press it remains in native completion. (VS030)

### Sword guard and charge branches

MHXX shield thrust table 42 exposes held charge `10:84` from clock 34, buffering from 24. Source CRO `+0x9F30` selector 1 requests `056A` from zero with blend 4, while the linked test.24 MH4G `4:38` starts that clip at 10. Later tests map this specific entry separately. Sword Y+A in test.93 starts `056A` at 40 and transfers to `05CD` on the first advancing current clock at or above 50. Early release and a frozen update cannot force the ordinary release. The shield-thrust path uses its own previous-clock criterion. (VS005, VS009)

The source four guard-sequence selectors `10:8C–8F` share CRO `+0xA4A8`. The immediate return-slash selector `10:8E` uses `056C` and a physical value 16. Test.15 initially sent it into common guard, dropping the hit. Test.16 restored native `4:33` in the two matched contexts. Startup-only guard routes retained native entry; their automatic continuation remained unresolved. (VS002, VS003)

## 3. Air entry and landing

Test.93 replayed the original and linked handlers with prior-airborne state captured before native reset. Its two re-hit variants select prior state 2 on a matching kind-1 hit (`06:66/67` target and `40:8D/8E` source). They apply the source vertical-velocity rule with timer 15. The 128 packet/physics variants included disabled cases, in addition to the retained 16 special-entry and 32 impact tests. Ordinary launches stay on the ordinary route. (VS009)

The two drawn sword R morphs `4:32` and `4:4D` use a dedicated `05DA` clip derived from source `05A3`, with matched component attachment and spark at 10. The native JPN change is at `0x00CABED8`. The landing change at `0x00CAC07C` considers contact before continuing a fallback fall on the same completion update. It chooses `059F` directly at simultaneous contact, then `0583` from 128. A late landing uses `05A0`. The test has nine early/same-update/late contact pairs, 26 starts and ten rows from six contexts. (VS009, VS016)

Two source-only cases remain open. The scene object `uShellOt003` has no matching target producer and the stowed `05EA` entry has no verified target route. The target ledge climb uses its native `053D` because the source and target have different vertical root curves. These matters require source and target gameplay contexts or a matching object producer before adding any extra route. (VS009)
