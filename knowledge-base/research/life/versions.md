# Life modification history and regional integration

## Recovery policy revisions

The standalone modification emerged from a native no-cooldown experiment. Suppressing the success-only timer store left the original chance, healing argument, effect and admission intact. It allowed the 200-opportunity chance experiment. A subsequent prototype isolated recovery arithmetic using a 7.5% multiplier, preserving the unrelated damage coefficient and native HP writer. Low damage motivated the minimum-one rule, and rapid attacks motivated a separately managed appearance duration. (LS059, LS006, LS054, LS055, LS056)

| Stage | Behavior and boundary |
| --- | --- |
| Native | Conditional 30-residue roll, `trunc(X*0.25+20)` recovery, 1080-unit cooldown |
| No-cooldown diagnostic | Native success with timer store suppressed |
| Proportional prototype | `trunc(final_damage*0.075)`, then minimum one and shorter cooldown |
| Eligibility v2/v3 | Experimental additional source predicates; type-1C-only attempt missed the verified GP path; later prototype admitted the Impact GP family |
| Eligibility v4 | Experimental Element family expansion and signed-positive guard; still provisional and asymmetric in active Impact/Element coverage |
| Eligibility v5 | Active Impact and Element subtypes admitted, defensive GP excluded; upstream Gunlance vtable comparison still wrong |
| Standalone v6 | Correct Gunlance final-source predicate, full final whitelist, positive integer damage, cooldown 12 and custom duration 120 |
| JPN v6.1 candidate | Correct first-bind Life selector extraction in the custom visual wrapper |

The project recorded failed early predicate choices as well as successful test cases. An early type-1C hypothesis did not describe the damaging GP packet. The delayed active SAED phials were excluded in early variants; the final policy deliberately admits positive active ED/EE. During development a missed GP-only event, upstream Gunlance type-0x11 identification and zero-value minimum-one behavior each motivated a constrained correction. Those histories describe different code revisions and should retain their own scope. (LS018, LS026, LS061)

Standalone v6 uses a signed-positive amount guard before obtaining `max(1,trunc(amount*0.075))`. Its 12-unit cooldown is the shared native timer under the new reset value. A successful recovery may refresh the 120-unit independent appearance timer. This preserves one recovery cooldown for several targets and attack families. Near-simultaneous submissions can result in one accepted recovery. Positive-damage diagnostics without cooldown establish per-packet eligibility, while short production cooldown and appearance smoke tests establish behavior in their specific tested sequences. (LS061, LS036, LS037)

## Independently matched regional sites

MH4G JPN v1.2 has Title ID `000400000011D700`. MH4U USA v1.1 is `0004000000126300`, and EUR v1.1 is `0004000000126100`. The Western ports searched independently fingerprinted native images: unique combinations of Life RNG prefix, threshold tail, formula sequence, nearby apply setup and update caller resolved the regional cluster. Constructor/reference signatures then identified the source vtables and independent accumulator entry. The Japanese appearance helper's first 32-word window had 27 non-branch words matching both ported counterparts. (LS042–LS045)

| Native site or data identity | JPN | USA | EUR |
| --- | --- | --- | --- |
| Life eligibility mask test | `0x00BD1AF0` | `0x00BEBB18` | `0x00BEBB68` |
| RNG prefix | `0x00BD1BB0` | `0x00BEBBD8` | `0x00BEBC28` |
| Recovery formula | `0x00BD1BE4` | `0x00BEBC0C` | `0x00BEBC5C` |
| Native presentation callsite | `0x00BD1C18` | `0x00BEBC40` | `0x00BEBC90` |
| Native presentation function | `0x00B2DB58` | `0x00B44E38` | `0x00B44E88` |
| Recovery additive literal | `0x00BD1E50` | `0x00BEBE78` | `0x00BEBEC8` |
| Recovery cooldown literal | `0x00BD1E54` | `0x00BEBE7C` | `0x00BEBECC` |
| Timer helper caller | `0x00B0134C` | `0x00B18564` | `0x00B185B4` |
| Timer helper | `0x00AEFE68` | `0x00B0704C` | `0x00B0709C` |
| Appearance helper | `0x00B2ECA4` | `0x00B45F84` | `0x00B45FD4` |
| Damage accumulator | `0x00919598` | `0x0092FD6C` | `0x0092FDA4` |
| Type-3 source vtable | `0x00E4CDD8` | `0x00E6D3DC` | `0x00E6D3DC` |
| Type-1C source vtable | `0x00E4D8C8` | `0x00E6DECC` | `0x00E6DECC` |
| Final Gunlance source vtable | `0x00E4D158` | `0x00E6D75C` | `0x00E6D75C` |

The local cluster offsets differ by 0x1A028 in USA and 0x1A078 in EUR relative to JPN. Other helpers and the accumulator use different deltas. Applying a single global offset is therefore unsafe. Complete regional ambient function boundaries, resolver-local fields and event layouts remain less well qualified than the matched entries and vtables. Earlier port admission checks that expected Japanese diagnostics or native zero hook sites caused false failures. Correcting region-specific baseline identities allowed the true native matches to be accepted. (LS042–LS045, LS061)

The initial JPN, USA and EUR emulator packages passed release checks and cold-start identity in Azahar. The later timer-storage correction enabled successful Luma reports in all three regions. These were separately established stages; the earlier Azahar-only files retained an unsafe mutable location in an executable segment and are superseded for hardware. Current standalone rebuilding records show corrected IPS reconstruction for each regional file, with 959 bytes in each artifact. (LS038–LS041, LS047)

## v6.1 first-binding guard

The Japanese experiment addressed a selector equality defect localized to the private custom appearance wrapper, separate from the native honing admission. A captured selector word had the value `0xC002090E`: its high two bits encode Life while the remaining bits are nonzero. Standalone v6 compared the full word against `0xC0000000` on initial binding, so this valid selector could fail that particular check. A repeated recovery would still use the active-timer refresh path if one had already been established. (LS046, LS047, LS050)

The v6.1 builder changes exactly the private comparison at `0x00DCDF40` and the corresponding comparison literal at `0x00DCDFD0` to test high bits. It verifies the entire original IPS identity, preserves its patched-address map and compares all other bytes. Offline ARM replay used a stand-in for the native appearance helper. The 15 cases include two original controls, three distinct low-bit patterns under each of the four selectors, and a bad resource identity. The replay verified branch/return, five bindings, timer and expected helper invocation. Actual appearance execution was outside the model. The specific failing selector has not been reported in standalone v6 play, and the v6.1 package remains an offline-qualified experiment. (LS047, LS050)

## Integrated 3GX implementation

The maintained JPN source contains an independent replay controller using six native boundaries: admission `0x00BD1AF0`, RNG `0x00BD1BB0`, formula `0x00BD1BE4`, appearance `0x00BD1C18`, cooldown `0x00BD1C20`, and update `0x00B0134C`. It tracks locally owned player state, resource identity and slot bindings, reads the selector by shifting the word right 30 places, and uses an atomic flag to coordinate access to its Glow record. It restores owned slots to their previous values and retains a native replacement if the current handle changed. Partial restoration can be retried; the native appearance route remains available when custom application cannot proceed. (LS048, LS049)

The integrated special mask-bypass validates owner byte 1, source pointer, type byte, subtype byte and source vtable. It recognizes the type-3 active pair ED/EE, type-1C subtypes below 4 and type-0B Gunlance subtypes below 5. This is narrower source qualification than the standalone Gunlance vtable check. The maintained host policy models the desired positive-damage condition. In the reviewed base plugin replay source, the Formula handler reads the resolver local and clamps the computed amount to at least one without a separate `damage > 0` branch in that handler. The native gates and exact-source admission still bound the path; a zero-value eligible submission under that specific build has not been experimentally characterized. Consequently the host model alone cannot establish identical edge behavior in every integration revision. (LS048, LS051)

The integrated menus store the Life setting in bit 3. Recorded acceptance in 1.0.2 included Dual Blades and Impact AED. With the option disabled the replay controller supplies native decisions, formula, appearance and update behavior. The stored Glow record is plugin-managed memory. Its current-player/weapon-state/body identities gate subsequent updates. That avoids relying on a fixed standalone BSS word for plugin state. (LS047–LS049)

## Regional ownership and release limits

The JPN base integration reads actor root `0x0106C3F4`. The archived Western Modernized revision used `0x0108260C`, a battle HUD owner, for its local-player predicate. The related reviewed difference shows that an earlier Western implementation used `0x0108BB8C`. Later regional-fix work restored gameplay ownership to the latter while retaining the HUD root for presentation consumers. Offline owner fixtures covered matching, empty, stale, absent and replaced owner cases. Those cases establish the intended separation and behavior of the tested predicates; they cannot quantify how often an erroneous identity arises during real gameplay. (LS047, LS063)

The corrected standalone Luma reports qualify the standalone executable patch. An integrated 3GX package has different replay, synchronization and resource-lifetime logic, so each integrated regional/runtime qualification remains bounded to its own test record. The old v6 custom timer permission fault, standalone conditional nested-call alignment, possible first-use presentation transient and complete regional execution contract remain separate research questions. (LS038–LS041, LS046–LS049)

## Which zero check runs before the formula?

There are three different questions here. Does a packet qualify for native processing? Does its resolved damage have to be positive? What number does the formula produce if the packet has already reached it?

The standalone v6 gate rejects a signed nonpositive amount before calculating the minimum recovery. In the Japanese native path, the comparison at `0x00BD1BA8` checks an eligibility flag. The path initializes it to one at `0x00BD1B10` and can clear it at `0x00BD1B60`. The equipment and cooldown tests precede the last comparison. The damage amount uses a different location, the signed local at original SP `+0x24`. An earlier optional adjustment writes that local at `0x00BD1AD8`. Reading a nonzero flag here does not establish that the adjusted amount is positive. [LS018, LS073]

We reconstructed the eight distinct C++ sources used across 15 build stages. After replacing the region-specific continuation with a common label, the three formula bodies matched exactly. When enabled for the local player, this branch reads the saved amount. A failed read takes the original path. On success it converts the signed amount to single precision, multiplies by `0.075f`, truncates and applies a lower bound of one. [LS048, LS071, LS072]

| Supplied signed amount | Policy with all other gates open | Arithmetic after a successful read |
| ---: | ---: | ---: |
| −27 | 0 | 1 |
| 0 | 0 | 1 |
| 1 | 1 | 1 |
| 26 | 1 | 1 |
| 27 | 2 | 2 |
| 100 | 7 | 7 |

Run `python -B knowledge-base/tools/compare_life.py` from the repository root for all twelve integer inputs, including the signed limits. This is a source comparison and host arithmetic check. It does not execute the plugin. No accepted test shows a nonpositive packet passing every prior check in one of these builds. Whether such a packet could heal the hunter remains open. The extra research check changes no package, hook or policy. [LS051, LS072]
