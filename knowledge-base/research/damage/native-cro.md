# Native CRO damage display: progression and unresolved renderer entry

## First native HUD binding

Scope: MH4G JPN v1.2. Early static tracing deliberately separated value formatting, glyph lookup, packed records, queue submission and the screen consumer. `0x00B14168` contains field-registration information but did not establish a live Gunlance shell counter. Several paths were useful static candidates. The original leads at `0x006889CC`, `0x00B79368` and `0x00B8B09C` describe different controls. The last reads a signed halfword at a fixed offset, `+0x52A`, from the selected actor work. `0x00B86CF8` formats unsigned values with optional zero padding. `0x00B7EC9C` consumes table `0x00DCFAB8` of resource slots. This table was disqualified as a proven digit atlas. Generic `0x00CBC594` and `0x00ACF458` were metric/record candidates; a CommandCache branch alone did not establish final GPU submission. [DS026–DS028]

The observed native ammo path provided the first closed value-to-visible link. `0x00B23930` returns the selected ammo count, with `r10` identifying the selected index at `0x00B726B4`. At `0x00B72720` a call to `0x00ACDD50` takes the active numeric-widget receiver in `r0`, parent layout in `r1`, UTF-16 payload in `r2`, and length in `r3`. The operator relayed an observed contribution of 35, which became the two UTF-16 digits and appeared in the existing ammo control. Returning control to the original path restored 99. This proved an active control and repeated refresh, under manual mediation. A renderer-independent HUD object, automatic every-hit consumption and a safe direct call from the combat hot path were still unproved. [DS006, DS027]

### Rechecking the numeric paths

The earlier observations are retained in DF153 through DF162. In three independent program images, the [selected ammo test](../ammo_hud/count.md) reaches both JPN sites and their overseas equivalents. It supplies 35 and 99 in the inventory. It never substitutes a combat value or asks a renderer to draw.

| Lead | What the controlled call establishes |
| --- | --- |
| DF158 | [Shared item grid](../item_grid/selection.md) with separate offered and held quantities |
| DF159 | [Wystone slots and weapon panels](../weapon_hud/stones.md) under the battle frame |
| DF160 | [Signed weapon value](../weapon_hud/numbers.md) with a minimum of two printed positions |
| DF161 | [Two unsigned substitutions](../ammo_hud/labels.md) with template-dependent padding |
| DF162 | [Twenty-one groups](../weapon_hud/rows.md) of parent and alternative indicators |

The distinction matters when comparing the CRO experiment with a 3GX damage read. The captured quantity on a HUD call is not evidence of a change to monster HP. For that comparison, trace the combat event and HP writer independently.

## Font and lifetime

Early resource names `font_jpn`, `lobby_font`, `end_font_jpn_00/01` and `sysfont_BM_NOMIP` represented loaders and resource clues. `CreateTextureNum` belonged to setup evidence. None initially established a numeric atlas. Later EV573 matched 200 bytes of captured decimal records to both the base and update Japanese LFD at file offset `0x168`. Each record is `0x14` bytes; the codepoint begins at zero and the low byte of the word at `+0x04` selects page. All ten records selected page 0. The LFD page count at `+0x0C` was 2 in base and 6 in update. The page-table offset at `+0x20` selected `0x248D8` and `0x69FF0` respectively, with `0x24`-byte page records. The corresponding page-zero texture name is the same in both versions. This is a verified file-level join; the dynamic resource, texture, residency and GPU lifetime need separate evidence. [DS028, DS035]

EV118 examined a concrete six-page font object. Its vtable `0x00E3D6B0` supplies population `0x0023AF80` at virtual `+0x2C` and deleting cleanup `0x0023B1CC` at `+0x04`. The population loop obtains a resource into page `+0x00`, copies its texture pointer from resource `+0xD0` to page `+0x08`, and retains the texture via `0x00622C28`. Cleanup releases the texture via `0x00622D14` and the resource via `0x00BC8848`, clears both page fields, frees metadata and clears font `+0x64`, invokes base cleanup `0x00BC8924` and finally frees the shell. A texture reference at `+0x08` is distinct from its stamp at `+0x04` and from the parent's ref at `+0x48`. Last-reference texture release can queue through `0x00BDF47C` or dispatch destruction. In 96 executable cleanup-order controls the release functions and allocator were doubled. The known order and references do not qualify GPU completion or forbid a font reload which frees old metadata. [DS063]

EV1233 later added conditionally qualified parent/Common and cache mutex snapshots, incrementing a real font ref before reading metadata and releasing that increment within the same synchronization interval. The material path `0x00AD1710`→`0x005CC304` accesses T with timestamp `+0x04`; the Q object at `+0xD0` must still refer to the separately held T. The checks distinguished temporary borrow, separate retain, and later per-call material protection. The offline implementation covered four material cases, including a real ARM path and stale/missing input refusals. The known layout call `0x0021F4EC`→`0x00BA6B7C` can also alter Q's `+0xD0`. Matching pre/post pointers and two named locks cannot exclude all intermediate changes or synchronous reentry. [DS060]

## CRO loading, publication and owner boundaries

EV262 established one shared R3/Q9 architecture rehearsal in Azahar. All 50 unique hook values were matched against the pinned manifest. The loader reported 128 KiB, publication phase 3, zero cache faults and 50 committed transactions. Its complementary HUD handoff reached phase 3, epoch 1. The operator reported normal quest entry, return to village and exit. This rehearsal excluded number resources and drawing. [DS029]

In the later EV629 fixed-library candidate the module was 28,672 bytes with 21,068 RX bytes and no static RW or automatic callback. The fixed `0x02400000` destination was a placement requirement. The cold UPDATE path ran successful QoL update, prepared the page, reached the existing adapter loader/handoff at `0x0204A000`, with a native-start-then-module-load bridge and the sole transaction publisher at `0x0203F000`. The library did not run rendering on load. Its proposed 64-byte record was at adapter page A `+0xF60`, adjacent to transaction `+0xF00`, handoff `+0xF20` and H descriptor `+0xF40`, with final page guard `+0xFFC`. Its 16 words represented phase, source, capacity, file object, read count, map, transport, IPC, extent, identity, close, attempts, borrowed service, epoch, magic and reserved zero. These were author-defined module state and offline placement fields. They do not establish the corresponding runtime mapping or lease. [DS036]

The allocator investigation showed `0x0033B914` selects recursive synchronization by flags bit 2; the helper `0x0010C064` records TLS ownership and depth, and `0x0010C0C8` releases on final depth. `0x0033B888` is a size query (virtual `+0x3C`); actual free begins at `0x0033B7E8` (`+0x38`). This corrected a free-versus-size mistaken identification. The post-unlock reread at `0x0033B9AC` can select full zeroing when bit `0x80` is present, erasing an early receipt before return. The 15 selected ARM model runs established uncontended/recursive behavior and zeroing under flags 6 versus 0x86, omitting contention and live allocation. Independently validated mapping, complete extent, source ownership, flags stability and lifetime were still prerequisites to a durable lease. [DS037]

## Fixed values, revisions and animation

EV517 showed a gold fixed 123 with flicker. The paired EV530 observation found that native upper selector 0 with retained selector 0 advanced draw attempts, while selector 1 with retained selector 0 did not. The partial EV531 correction accidentally removed a later reload of startup state and was rejected. EV532 allowed both current binary selector phases after the private session was established while keeping the frozen capture/publication selector relation and the initial construction equality. The compiled matrix covered 19 cases and eight cadence controls. One native CPU replay covered 180 batches. The operator then reported steady 123 above the hunter for approximately 8–9 seconds. [DS030, DS031]

The terminal snapshot gives 601 qualified visits, start 1, budget 600, last accepted tick 600, 599 attempts and 599 returns. Initial visit deliberately skips drawing; expiry visit closes before submission. This distinguishes qualified calls and CPU progress from presented frames. The coordinate was fixed, with source `(176,140,0)` and group translation `(24,20,0)` in the archived CPU input. No precise world-hit tracking was established. [DS030, DS031]

EV534 developed the detached event/HP-confirmation/job pipeline with 267 integer formatting controls and full 1–10 digits through 4,294,967,295 in capacity tests. Synthetic old/raw/final HP 100/0/97 admitted loss 3 independent of contribution 35. Real HP values in the correlator remained limited to the signed-positive range. Missing native 0/4–9 glyphs were modeled at that stage. EV535 added one immutable active event, five GUI-derived scale/alpha/position curves, 220 ms entrance, 550 ms hold, 330 ms exit and 24-unit rise. Those timing/pivot mappings are project design choices. Seven animation phases reached native CPU records, but the multi-number renderer and actual animated pixels were unproved. [DS032, DS033]

EV542 narrowed integration to a single manually selected observed contribution with complete decimal formatting. It modeled 2-, 3-, 4- and 10-digit paths and 156 focused cases, with a GDB-file syntax fixture that used synthetic local file-backed memory. The later operator trial confirms stable 39 from a captured Tigrex shot and a visible synthetic 1000, with unchanged ammo digits. The 39 record was matched at `0x0090B7F0` and manually published. No same-shot HP change was measured in that trial. The display is therefore an observed contribution and a manual bridge, not automatically settled final damage. [DS034, DS053, DS059]

EV551 isolated the renderer parameter snapshot: renderer `+0x120..+0xE80` copies 3,424 bytes to private page `+0x1000..+0x1D60`; command cursors/counts and native save slots are excluded. Return 2 retains quarantine rather than restoring over uncertain shared state. Twelve ARM scope cases included success, stale identity, nonreturn and post-emission conflict. Capacity tests modeled two managed and two simple wrappers: requested total `136 + 192N` bytes for N glyphs across poses, yielding 2,440 bytes for 1000 at three poses. The fixture tested all eight staged allocation failures. Native allocation, shader/texture resources and retirement were separate conditions. [DS062]

## EV1233 diagnostic frontier and final pause

R378 static crosschecking narrowed the native renderer `0x00AD7558`, an eight-slot loop with record stride `0x1A8`. Slot i begins at `entry_r0 + i*0x1A8 + 0x18`. The active, blocked and group checks read bytes at slot offsets `+0x10`, `+0x12` and `+0x16`. Measured from `entry_r0 + i*0x1A8` these are `+0x28`, `+0x2A` and `+0x2E`. The group comparison uses the full saved value of `r3`. The caller reaches `0x00AD97D0`; its first return is tested at `0x00AD7660`. The two Common call gates at `0x00AD78E8` and `0x00AD7CFC` each freshly load `0x01037EA0`, invoking `0x00ADCCE4` at `0x00AD78F0` or `0x00AD7D04` on nonzero. A preceding dispatch at `0x00BDBB9C` selects the native target dynamically. A pre-instruction stop proves captured operands only. [DS038]

R379 captured the first-slot predicates and `r0=1` returned from the helper at `0x00AD7660`. R380 then observed the next natural route:

| Stop | Evidence |
| --- | --- |
| `0x00AD7670` | Slot setup pointer zero, saved scene argument nonzero. |
| `0x005C6F9C` | Natural setup call with `r2=1`, `r0` renderer, source `r1`, and LR `0x00AD76B4`. |
| `0x00AD76B4` | Exact return. Renderer arena cursor `+0x14` advanced `0x5C0` and entry count `+0x38` rose 1→9 while end, base and capacity were unchanged. |
| `0x00AD78E8` | Fresh nonzero Common operand. |
| `0x00ADCCE4` | Entry reached before prologue, same operand in `r0`, same renderer in `r1`, LR `0x00AD78F4`. |

The `0x00AD7558` frame delta was `0x88` bytes. The setup routine has its own early return, and the caller ignores its return value. The Common call entry occurred before any body instructions or writes. The saved audit joined 12 native occurrences and recorded the final empty breakpoint table and stopped closure. Gate 7 and Gate 8 remained incomplete. Renderer identity/arena delta supports the observed cell changes, while usable Common data, valid native allocation, returned draw, accepted CPU submission, GPU use or completion, stable animated 1000 and hardware behavior remain unknown. [DS039, DS040, DS052]

The native CRO research remains paused. The source recovery and archived checked fragments establish useful implementation history; the original complete native build still depends on missing builders, test drivers and private inputs. The later 3GX implementation is documented independently. [DS052]
