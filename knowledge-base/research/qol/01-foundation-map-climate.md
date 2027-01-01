# Foundation, native UI, map and climate (Q1–Q8)

## A semantic adapter design

The initial research began from convenience cheat evidence. A persistent write or forced value could expose a native execution family without establishing the object's identity, the meaning of a field, or a suitable hook. The production direction was to recognize an eligible native event and modify the smallest relevant result. Map selectors remained confined to their native callers, climate protection remained confined to environmental paths, and sharpening reused the game's own current limit calculation and tier notification. The investigation preserved unsuccessful candidates and kept mod state outside unowned native memory. (QS003, QS004, QS008, QS029)

The historical Q2 architecture used an independent CRO policy module and a framework adapter. The adapter mapped the module, checked the target image and lifecycle, validated current state and invoked the policy with a small event. Disabled, invalid, stale, busy or uninitialized module state fell through to native behavior. The eventual 3GX path used Shared Adapter hooks, exact displaced-word checks and replay frames. Shared native instructions have a single adapter owner that dispatches its consumers. Exclusive feature hooks can be withheld when their own guards fail.

Q6 compacted duplicate guards with 1,392 differential entry cases, 84 linked map cases and 15 sharpening cases. Static main usage fell from 3,500 to 3,456 bytes and auxiliary usage from 784 to 744 bytes. Q7 combined entry paths and shared climate routing, leaving 416 bytes free in the main region and 256 bytes in the auxiliary region. Its dynamic guard/routing code used 736 bytes in an existing owned core RX slot. Free space was fragmented, so the sum did not establish a contiguous allocation. Q8 compacted a separate healing component and saved another 96 static bytes; its accepted field regression supplied no new per-feature QoL proof. (QS011, QS012, QS013)

The Q6 reports contain ordinary and supply whetstone readings from 99/300 and 168/300 to 300/300. The player also confirmed map, tracking, capture, both climates and normal exit. The pasted live readback omitted the full gate-byte success line. Q7 included static/dynamic identity matches, two sharpening trials at 139/300 and 137/300 ending at 300/300, and a reported regression pass for the same gameplay features. Q8 reported healing for ordinary attacks, AED, SAED and Gunlance shelling/Full Burst, with GP phials excluded. Its coverage belongs to the scoped cross-component regression. In each stage the operator reported a normal exit. These are bounded user-observed Azahar results. Exact shutdown callbacks and physical console behavior remain unverified. (QS011–QS013)

## Q3 map permission, tracking and capture

The active native skill-query helper in the JPN 3GX source is `0x00CE782C`. Four call sites invoke the original helper before adjusting its return value. The mod replaces only a zero result, checks the expected selector and applies the proper feature and current-owner gate. Nonzero results remain native, including non-boolean values. The map and tracking/capture controls are independent. (QS014)

| Native JPN site | Selector | Role |
| --- | --- | --- |
| 0x00B70774 | 0xD9 | Draw-side map visibility |
| 0x00B8D36C | 0xD9 | Native map UV/load policy |
| 0x00B802BC | 0xBD | Tracking membership |
| 0x00B851A0 | 0xBF | Capture indication membership |

The caller-level override leaves the game's monster placement, area updates, capture threshold and presentation under native control. A Q3 user-operated test found a visible map without the item, a monster marker before capture-ready health, a flashing marker at the user-identified threshold, and an updated position after an area change. Exact threshold values and universal monster behavior remained open. A previous theory that framework instability caused debugging failures was withdrawn after the player reported that village GDB worked with cheats disabled. The reported association did not isolate a specific failure mechanism. (QS007)

### Regional missing-background corrections

The European report described icons over a missing upper map and a lower map that returned on re-entry. In the v1.2.5 offline replay, a valid cache key could retain missing or stale layout/background pairs. The optional callback at the JPN site `0x0058F6DC` tests the cache at `0x010655CC`. Its retained key is at +0x1A0, the layout at +0x00, and the two paired entries at +0x60/+0x64 and +0x68/+0x6C. When a current, nonzero layout lacks those pairs under a matching key, the override returns zero to let the native resolver retry. It does not change the lookup/store sequence or texture coordinates. All 207 delayed-pane sequences across the three regions recovered on the next eligible call in ARM replay. (QS003, QS014, QS016)

This fix was distinct from the later resource-routing fault. A USA English read-only stage 05 observation found a live icon/table set and missing matching upper-layout resource. Western stages 02, 04, 05, 15, 17 and 18 use language-prefixed paths. Five localized archives per affected stage and region were needed. MapFix 1.2.6 test.1 added 60 files whose hashes matched the original regional resources. Stage 01 and individual room maps have different native paths. Japanese archives already carried the layouts. The post-fix rendered Western maps remain an open live check. (QS003, QS016)

The next RegionalFix test.2 corrected active hunter ownership. JPN gameplay actor and battle HUD roots are 0x0106C3F4 and 0x01062ED4, respectively. USA/EUR use 0x0108BB8C and 0x0108260C. Earlier Western code could reject a current hunter because it used the HUD root for gameplay. Map drawing, map-load UV policy and the gathering prompt legitimately use the HUD. Action, sharpening, climate, gathering input/timing, tracking and capture follow the gameplay actor. A controlled five-state split-owner replay crossed matching, stale, blank, missing and replaced values. The revised Western banks matched Japanese behavior. The frequency of these states in a running game remains unknown. (QS016, QS017)

## Q4 cold and Q5 heat

The cold research found two distinct mechanisms, the native maximum-stamina decay rate and the Hot Drink timer/visible state. The JPN player work pointer is at player +0xA29C. A user-provided snapshot corroborated the work +0x6C Hot Drink field by comparison to the earlier flat cheat chain. The protected cold branch at 0x00B10BE8 goes to 0x00B10C14 instead of the ordinary unprotected path. The native region values 3 and 4 are the admitted cold cases. 96 combinations and 288 native runs in a modeled fixture compared native untreated, proposed protected and positive Hot Drink states. Their resulting countdown/rate matched for the protected cases. Cold simulation used no writes to the drink timer. The initial rate experiment had no shiver or expiry proof. (QS008)

Subsequent cold idle and UI research used local actor/work checks and environmental flag tests rather than constantly refreshing timers. The current replay source uses flag bit 0x400 for cold and 0x200 for heat at work +0x1F4. The climate sites replay the original branches and ARM condition status, then select the relevant native protected continuation only for the validated actor and region. Heat covers regions 1 and 2, the damage path, recovery interaction, idle and UI paths. (QS009, QS010, QS015)

| JPN native edge | Address |
| --- | --- |
| Cold rate | 0x00B10BE8 |
| Cold idle tests | 0x00B29544, 0x00B386F8 |
| Cold UI | 0x00B83578 |
| Heat damage | 0x00B19550 |
| Heat recovery | 0x00B545B4 |
| Heat idle tests | 0x00B294B8, 0x00B38684 |
| Heat UI | 0x00B83668 |

The Q5 user reported no panting, continuous HP loss or red/green HP flashing in heat, successful area transitions and sharpening, normal cold behavior in a second quest and normal exit. The controls preserve regular stamina loss, skill effects, combat status and non-climate terrain effects. Precise long-duration climate rates, wider hazards and hardware remain separately unqualified. (QS010, QS015)

## Settings and native menu revisions

The maintainer's settings format uses two 20-byte little-endian records, magic 0x314C4F51 and FNV-1a over the first 16 bytes. The Whetstone bit 4 mirrors historical bit 13, and the combined Tracking/Capture bit 6 mirrors bit 7. During upgrade either earlier OFF value keeps the corresponding combined control off. Unknown supported options generally start on. Versioned settings distinguish old standalone profiles and later native START screens. (QS019, QS080)

In earlier Q15/Q17 integration tests the Japanese archive signature was stale. A failure of the locale check returned zero, so START retained two original pages and omitted Mod even when its hooks installed. START test.3 corrected the size/hash checks while preserving all 37 resource members. It exercised both Japanese locale choices, both initial load orders and both START contexts, rejected missing/wrong resource pairs and checked the ten Western layouts offline. No full manual menu retest accompanied that repair. (QS003, QS040)

The 1.2.6 diagnostics revision added read-only status under L + R + SELECT while START → Mod remained the settings entry. Native preimage refusal and framework rejection were tested one-at-a-time across 234 sites per region. The Japanese locale selection accepted compatible numbered font directories with 2–16 sheets and retried temporary read failures. Unavailable resources follow the stock path. That startup replay used synthetic inputs and CPU-side state; third-party font rendering and physical controller checks were still open. (QS003, QS016)

See [the regional address index](findings.tsv) for the individually listed 3GX sites and their three independently mapped game images.
