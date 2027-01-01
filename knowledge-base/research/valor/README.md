# Valor Charge Blade reverse-engineering studies

The Japanese prototype investigated MHXX W14 (Charge Blade) and implemented selected Valor action families on MH4G JPN v1.2. The later R2 branch extended the integrated plugin to MH4U USA and EUR v1.1. The two Valor styles in the mod have different state ownership and deliberately retain several MH4G rules.

| Study | Main subject |
| --- | --- |
| [Native dispatch and command selection](dispatch.md) | Action identity, command tables, input decoding, branch priority, aerial transitions |
| [Discharge, shield and hit registration](discharge.md) | ED II/III, profile publication, phial accounting, charged attack selection and gauge |
| [Steps, guard and sheathe](defense.md) | Direction, evasion, guard grades, fast morph and contact recovery |
| [Hunter Arts](arts.md) | Gauge ownership, Evasion, Readiness and Ripper Shield III |
| [Sound, motion and effects](presentation.md) | Asset conversion, effect ownership, request state and observed limitations |
| [Regional qualification and release records](regional.md) | R2 profiles, identity, memory, build tests, v1.2.8 |

The [finding register](findings.tsv) provides individual native sites, object offsets, controlled-test observations, corrections and unresolved questions. Its [source register](sources.tsv) identifies each source by a stable ID and SHA-256. Parenthetical source IDs in the studies refer to that register. The underlying game inputs and historical traces are independently retained. The studies describe derived findings in original language.

### Evidence interpretation

Each finding has its own scope. A grades a direct structural determination or a controlled result supported by the examined native path and the corresponding checked implementation or files. B grades a specific static inference or a limited fixture observation. C grades a bounded report from play observation. U marks an unresolved interpretation or missing control. X preserves a contradicted or withdrawn proposition. These grades do not imply a global ranking of the feature's maturity.

Addresses in the three regional columns refer to the indicated update's native image. A hook site or an interior branch remains distinct from its containing function and from the plugin callback. MHXX addresses and CRO offsets appear in claim descriptions when relevant. Motion time is expressed in the animation's own clock units. Host elapsed time, render frames and input updates require their own measurement. The simulations supply such services as collision records, allocator responses and motion completion at their boundaries. Neither successful simulation nor successful packaging establishes retail collision parity, displayed pixels, audio output or hardware stability.

The December 21 development archive recorded a full read-back with CRC and SHA-256 validation of its evidence and build entries, plus a selective restore test that recovered duplicate-linked contents. Its index allows historical sources and test stages to be recovered by researchers holding that archive. The evidence index here uses the reviewed surviving reports and source files, with their own exact hashes. (VS028)
