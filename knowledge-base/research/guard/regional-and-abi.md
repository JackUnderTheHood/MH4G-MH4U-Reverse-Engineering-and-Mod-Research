# Regional release qualification and ABI

## Address and ownership map

Each update was identified and its runtime code mapped independently. Relevant native function structures, action semantics and callers were matched before branch targets and absolute literals were recomputed. A shared gameplay Action identifier can coexist with different code and data addresses in different builds. (GS043, GS045)

| Site or range | MH4G JPN/localized v1.2 | MH4U USA v1.1 | MH4U EUR v1.1 |
| --- | --- | --- | --- |
| Title ID | `000400000011D700` | `0004000000126300` | `0004000000126100` |
| Slot recorded by the original IPS builders | `0106C3F4` | `081C7CD0` | `081C8140` |
| GP mask entry | `00B56160` | `00B6D440` | `00B6D490` |
| Fast-contact write | `00B05538` | `00B1C750` | `00B1C7A0` |
| Charge result entry | `00B05488` | `00B1C6A0` | `00B1C6F0` |
| Native burst submitter | `00CA92A8` | `00CC4350` | `00CC43A0` |
| Standalone fast v4 cave (inclusive) | `00DCDEF8–00DCDFFF` | `00DECEF8–00DECFFF` | `00DECEF8–00DECFFF` |
| Combined v1 cave (inclusive) | `00DCDCE8–00DCDFFF` | `00DECCE8–00DECFFF` | `00DECCE8–00DECFFF` |

The 264-byte standalone uses two hook sites and a third IPS record for the cave. The 792-byte combined overlay adds the charge result entry and therefore has four IPS records. The final releases keep mod-specific program flow distinct from the native entry addresses above. These are the independent regional results for the original IPS builds. The later plugin has its own address qualification and owner arbitration. (GS015, GS043, GS045)

The common mask hook overlays an original function entry, receives a player and requested mask, keeps the caller's observable register state consistent, replays the displaced instruction and resumes the original helper. The fast-contact hook overlays an interior write where context and result registers differ from the setter's entry ABI. The combined charge hook admits group 5, 3–5 using the original entry's arguments, preserves caller flags and live registers for a linked burst call, then selects return or original-entry replay. Recoil, red-shield status and Action are independent eligibility tests. An interior-site hook, original function prologue and a replacement function have different preservation requirements. (GS001, GS017, GS045)

## Why the regional ports required individual acceptance

The original work compared full function signatures and caller relationships rather than matching one constant. Complete zero-space verification, instruction relocation, branch/literal recomputation, register/LR/flags preservation, IPS round-trip and deterministic package checks preceded game testing. Early Azahar transfers of large ranges could fail; bounded verified chunks were used to support independent USA and EUR mapping. USA's direction-complete v3 required its own fifth entry and completed about 22 minutes of mixed emulator play with all five overlay state words zero. EUR's first title-screen installation observation showed only the bytes had been applied, so the game was restarted and tested from an idle quest map. (GS009, GS011, GS045)

During EUR v4 testing, two crashes while climbing stopped candidate testing. The discovered simultaneous foreign-region cheat wrote the USA address `00B96958` into the EUR image, altering an instruction in a climbing function. The observed crash was at `00B96990`. A cold start after removing that cheat cleared the persistent runtime write. The same GP candidate and route then passed five climbs, followed by the feature matrix. This bounded control distinguishes the particular crash from the GP patch in that session. It does not establish global compatibility with other cheat programs. (GS008, GS045)

The final formal releases for all three regions are standalone v4 and Combined v1. The source release identifies each by exact build, separate archive, Title ID, manifest and checksums. The standalone USA and EUR images were qualified after their combined trials, with independent installation and short acceptance rather than directly claiming that a trimmed build inherits the combined runtime result. The historical `v4` archive containing only v3's code and new mechanism documents was withdrawn. The migration later reproduced all six IPS and ZIP hashes using compatible compression and checked the supplied regional update images against expected original sites and zero cave. That verification adds evidence about the migrated files. (GS008, GS043, GS045, GS058)

## Runtime experiment and recovery boundaries

Historical runtime analysis used operator-executed preflight, installation readback, smoke, feature observation, final state inspection and restoration. The debugger frequently struggled with expression parsing, sparse guest memory, same-value watchpoint stops and broad high-frequency caller traces. Narrow guest loggers with small bounded buffers were used when they discriminated the competing explanations. The no-contact smoke directly preceded actual contact where a new site or wrapper could alter ABI state.

A diagnostic originally generated instructions unavailable on ARM11/ARMv6K. Transparent return probes succeeded while this logger crashed even when its memory operations were removed. Replacing the incompatible construction with ARM11-compatible literal loading and preserving registers allowed the intended bounded observations. In a separate motion getter alias wrapper, rejecting a nonmatching case branched around the flags restore, misaligning the saved stack and returning to an invalid address. The corrected branches both reached the flags cleanup and a new-process smoke passed. Other historical failures included premature lifetime cleanup, expired field addresses and returning to a literal. Each crash or remote failure was isolated before another candidate. (GS001, GS007, GS046)

The emulator's successful memory write to a code cave does not establish that a physical console maps the same segment writable. The final standalone and combined IPS source and release use native-timing hooks without retained diagnostic counters or the writable overlay-state mechanism of v3. Their original published acceptance covers Azahar 2126.0, with CPU JIT enabled for later dynamic runs. The migrated component records retain dedicated multi-hit attacks and Old/New 3DS Luma3DS play as open checks for these exact IPS packages. (GS016, GS042)

### Shared-space conflicts

The AED integration audit confirmed that JPN's executable tail zero interval starts at `00DCDCD4` and ends at `00DCDFFF`, leaving only 20 bytes before an existing combined 792-byte overlay. The adjacent higher range from `00DCE000` has native data references. Later zero spans are insufficient evidence of executable permission. The related Life v6 merged GP package already uses the full 792-byte interval and the successful-contact hook. Its hardware-compatible timer used RW BSS at `0106CFFC`; the neighboring `0106CFF8` remained a candidate for AED ownership pending separate xref, startup-zero and occupancy checks. AED diagnostics used RX space for transient state, an emulator-only condition. (GS047)

The current shared source routes features through coordinated action and GP-window adapters. Features claiming the same native hook and cave require a single implementation with one dispatcher or other established ownership protocol. The source checkout documents the later combination, including that individual mechanism toggles and presentation have separate policies. The original two IPS choices and unresolved AED integration must be assessed at their specific release dates and address maps rather than treated as independently composable. (GS042, GS044, GS047)

## Two different sets of player addresses

GF020 and SF007 agree on the Japanese slot. For USA and EUR the original GP builders record `0x081C7CD0` and `0x081C8140` respectively. The later [R2 writer and getter study](../adapter/identity.md) identifies `0x0108BB8C` in both western titles. The original builder values describe those patches only. They do not establish a stable western alias for the current native root or prove that the two locations held the same pointer in a given session. Check the [QoL ownership investigation](../qol/01-foundation-map-climate.md) before using a HUD owner as a player reference.
