# P7 performance, address qualification and release validation

## First-hit cost attribution

P6/P7 used ordinary Azahar guest work samples, separate host development captures and linked ARM replay. A whole-frame onset peak cannot be assigned to the digit renderer using the guest draw counter. In six previous developmental host captures, the first Pierce contact followed launch by four to ten host frames and the first number preparation occurred on the next frame after the hit. The same projectile identity (`0x3F020401`, JPN vtable `0x00E4CD68`) was used. [DS050]

| Host capture | Resolver elapsed (ms) | Nested JIT overlap (ms) | Number preparation (ms) |
| --- | ---: | ---: | ---: |
| D11 | 2.0131 | 1.7401 | 0.3290 |
| D12 | 2.1260 | 1.8001 | 0.3339 |
| D13 | 2.0495 | 1.7659 | 0.3279 |
| D16 | 2.6078 | 2.2385 | 0.6960 |
| D17 | 2.6384 | 2.2906 | 0.0273 |
| D18/P5 | 2.9564 | 2.4820 | 0.0291 |

The D18 resolver JIT overlap included 0.4277 ms across 32 translations in contact policy, 40 in replay policy and one in explosion reading. It had previously run a development-host precompiler. The ordinary P6 first stock Pierce frame reached 31.7885 ms about one estimated sample before publication. Two siege cases peaked at 21.2418 and 25.9497 ms before publication, with no Life events. The stock P6 native tick-to-HUD interval 0.404 refreshes differs from 0.732–0.751 in the prior host captures. Guest ticks cannot time host compilation. These data qualify cold compilation as an observed contributor, with onset dominant cost unresolved between translation, native effects, other game and preparation work. [DS050]

The actual P7 change adds one private contact-policy rehearsal as the third step before real contact, using the same linked checked helpers, a private projectile example and classifier data. No live owner hook, native gameplay function, actual queue, locks, GX publication or generation is executed early. A real contact cancels remaining private work within the original 120-callback bound. Successful 14-step mask W3FFF identifies completion of those calls and does not measure host cache residency.

The first modeled aggregate had contact stack depth 696 bytes; the shipped split reduced it to 528 (P6:512). The ledger fixture measured 648 vs 632 bytes. Across twelve contacts P7 added 1,392 estimated guest instructions. Model replay preserved event payloads. Order-balanced Dynarmic translation measurements covered 24 measured sets per build/mode after discarded first trials. Unseen first-contact starts fell 135→97 tracing off and 165→127 tracing on. Median translation ms fell 4.3690→3.8340 and 5.3627→4.6239. Startup translation median with tracing off rose 26.69→29.79 ms and the startup gained 81 distinct starts. These measurements translate selected starts in a controlled model, with no execution of generated target code, and are not an estimate of FPS. [DS050]

## Four P7 field schedules

The stock field audit matched four guest traces, four host work CSVs and installed files. Saved settings were 7×, Vulkan, JIT and full CPU/frame limits, with Life and display active. Per-run overrides and cache history were unknown. All four masks reported W3FFF. Menu signature alignment estimated publication row using adjacent low-work samples. On 16 historical marked controls it found 15 correctly and abstained once. The P7 field runs had no common host markers; the origin is therefore estimated. [DS049]

| Run | Pre-contact median ms | Onset peak ms | Sustained median/P95/max ms | Lists / frames |
| --- | ---: | ---: | --- | --- |
| Pierce, twelve critical hits | 7.60 | 33.50 | 8.42 / 12.54 / 15.20 | 156 / 136 |
| Gogmazios Dragonator | 7.15 | 24.08 | 7.80 / 8.40 / 8.56 | 74 / 74 |
| Dah'ren Mohran cannon | 6.62 | 22.19 | 7.02 / 8.77 / 9.86 | 66 / 66 |
| Pierce, no critical hits | 6.89 | 31.24 | 7.52 / 8.47 / 13.38 | 136 / 136 |

Before values measure relative −78 to −19; onset −8 to +2; sustained starts at +3 and ends at last submission. All four onset maxima were at estimated row −1. None of the 400 sustained or 240 afterward samples exceeded 16.67 ms, including alignment origins shifted one row. The critical burst generated 3,156 quads versus 1,584 for ordinary Pierce: 1,188 extra digit quads plus 384 accent quads. Both contacted twelve times and reached eleven simultaneous numbers. The zero-critical run still had onset 31.24 ms. Extra accent/list work occurred later; the difference does not isolate its timing cost. P6 onset peaks for the first three tests were 31.79, 25.95 and 21.24 ms; P7 differed by +1.71, −1.87 and +0.95 ms in these individual uncontrolled runs. There was no consistent observed onset improvement. [DS049]

The 29 admissions began separately at age zero, had 66 consecutive paired samples, and target alpha decreased from 255 to 10/11. There were 412 active frames and 432 matching GX/P3D lists with success, same builder node, cursor ordinal+1 and P3D event 5. Slot counts across 0–5 were 69, 67, 70, 70, 69, 67. Both slot-5 checks passed each of 67 times. Quiet callbacks had no additional scans or receipts. This is guest trace protocol evidence and ordinary host timing association. It cannot establish GPU duration or independently measure visible continuity. [DS049]

## Region qualification

The Japanese baseline is MH4G JPN v1.2, title `000400000011D700`; Western ports are MH4U USA v1.1 (`0004000000126300`) and EUR v1.1 (`0004000000126100`). Static candidate address shifts were checked using separately identified update images, native code neighborhoods, literal references and branch destinations. The western update inputs were 16,261,120-byte native images. The normalized special USA interval `0x00C78214` to `0x00C78640` matched EUR +0x50 with both external destinations checked. Fourteen renderer startup spans were hashed per region. A common offset cannot by itself authenticate a mapping. [DS022]

All eight damage sites from the final release manifest are shown below. Labels describe their roles in the matching source. [DS010–DS012, DS019, DS023, DS064, DS065]

| Role | JPN | USA | EUR |
| --- | --- | --- | --- |
| Blast settlement | `0x00901180` | `0x00917920` | `0x00917958` |
| Poison helper call | `0x0090A224` | `0x009209C0` | `0x009209F8` |
| Poison death decision | `0x0090A3B0` | `0x00920B4C` | `0x00920B84` |
| Poison continuation | `0x0090A3C4` | `0x00920B60` | `0x00920B98` |
| Contribution observation | `0x0090B7E4` | `0x00921F80` | `0x00921FB8` |
| Upper rendering callback | `0x00AED60C` | `0x00B047F0` | `0x00B04840` |
| Resolver contact latch | `0x00BCFD98` | `0x00BE9DC0` | `0x00BE9E10` |
| Render transfer observation | `0x00BE11D0` | `0x00BFB238` | `0x00BFB288` |

These are hook sites and interior observation boundaries, not eight complete native functions. Each region has its own original instruction guards and title selection. The 59 shared hook-site words and 113 modeled registered sites (eight exclusive damage sites included) describe different overlapping inventories. [DS022]

Each region passed independent deterministic ELF/3GX rebuild, ON/OFF persistence and wrong-title rejection, and the native guard controls. All 122 modeled damage source payloads matched the parent, as did 16 peer profiles, 25 refusal controls and a distinct three-event batch. Four drawing schedules matched per-frame command hashes, 412 frames and 432 lists with six buffers; each also had 12 idle fixture frames with zero extra queries. These tests reuse modeled service, target and graphics states. [DS021, DS022]

## Startup issue and final release

The Western startup investigation tested a narrow R1 conflict fingerprint at USA `0x00B964E8` and EUR `0x00B96538`. Recognizing the changed tracking word required matching neighbors and all 16 other expected resident sites; arbitrary conflicts, changed neighbors, failed reads or additional mismatches refused with diagnostic details. The branch pattern cannot identify which software changed it. R1 lacked actual startup qualification and remained an experiment. The eventual USA and EUR retests used original P7 after an older ExeFS modification was identified. [DS025, DS021]

The final December 13 P7 package preserved the independently built regional binaries and paired regional archives. Readback matched all 17 installed-file members across the three player kits and header title checks. The source baseline tracked 196 inputs for JPN and 200 each Western region. The Japanese diagnostic P7 stress run and reported visual player acceptance have different scopes from the original Western P7 retests, where the operator confirmed visible numbers. Physical hardware qualification of standalone P7 remains absent. The original regional R1 experiment was excluded from the final release. [DS021, DS022, DS051]

Default settings were ON for a new title profile, size 10 and font weight 3; persistent OFF was tested, while size and weight were process-lifetime settings. Supported size is 6–18 and weight 1–5. The complete source/build history depends on existing private inputs, ARM compiler, CTRPF and SDK. The December archival cleanup retained finished digit atlas/mesh/bounds inputs and omitted former generation utilities. Regeneration from original game font is currently incomplete. [DS051]
