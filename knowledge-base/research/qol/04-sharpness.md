# Sharpening and sharpness HUD (Q1, Q2, Q12, Q13, Q17)

## Native sharpening path and fields

The JPN action dispatch at 0x00AFB584 loads a selector through the player body. Its table at 0x00AFB5B0 maps action 0x5A to 0x00AFCB84 and the internal sharpening handler 0x00B40DAC. The handler requests native motion 0x020D via 0x00AF54B4. A cursor predicate call at 0x00B41034 with threshold 260.0 enters the stock success checks; 260 is a motion unit and need not correspond to a display frame or wall-clock value. The selected item is consumed at 0x00B41074 through 0x00B561A4. The handler then selects ordinary 150 or alternate supply 100 recovery and calls the common sharpness updater at 0x00B4109C. (QS004, QS005, QS034, QS035)

The common updater 0x00B53F7C has other callers and operates on work resolved from player +0xA29C. It adds the delta, converts to signed 16-bit, floors nonpositive results at zero and clamps positive values to the current valid maximum. It computes the tier from native cumulative endpoints and emits the game notification. The initializer at 0x00AF9ACC uses equipment data via body +0x1C0, a resource-present limit calculation 150+50*n and a further selector-dependent adjustment of 50, capped at 450. The fallback is 150. This is bounded arithmetic evidence about that path. Universal equipment maximum derivation and the complete selector semantics were not established by the initial static analysis.

| Work field | Width | Meaning |
| --- | --- | --- |
| +0x293 | u8 | Current tier |
| +0x294 | s16 | Current sharpness |
| +0x296 | s16 | Active cap |
| +0x584 | u16 | Selected item-bar index |
| +0x586 | u16 | Item ID in the admitted sharpening context |

Native ordinary use changed 91/300 to 241/300 (red to green). The observed active item ID was 0x00A8; the idle candidate 0x0303 did not mean ordinary whetstone. The early static report had identified the alternate 0x0305 delta branch without an item-name assignment. Q2 user-operated Azahar later observed ordinary 66→450 (native delta 150) and supply 230→450 (native delta 100), with normal consumption, animation and exit. This corroborates the two item-specific paths without establishing every equipment combination. (QS005, QS006)

Q2 and the 3GX successor change only r1 at the successful native BL 0x00B4109C, preserving r0 player, r2 mode and continuation 0x00B410A0. Mode 0, action 0x005A0000, local actor and exact item/delta pairing are required. The candidate larger delta is cap minus current. If it would not exceed the native delta, or if the value/limit is invalid or the limit exceeds the signed bound, the original delta is retained. Native clamp and notices still run. The approach avoids a fixed universal cap, large signed-overflow delta or broad common-updater hook. (QS035, QS036)

## Q12 unlimited whetstone and roll cancellation

The quest-only spare and full-recovery option uses bit 4. A native quest bar identity sentinel (item 0x0790 quantity one in slot 44) distinguishes its lifetime. The visible item bar begins at body +0x236, with four-byte item/count rows. The ordinary pouch indexes 8–39 are checked first. If there is a real stone, the mod removes an existing spare and moves selection back to the real item if needed. When the validated quest is active and a real stone is absent, an empty spare row between the normal pouch and empty-hand sentinel is offered. The mod keeps the exact row identity and renders ∞ only for its spare stone 0x00A8. Native supply stone 0x0305 follows its own transaction. (QS034)

The spare guard writes neither a universal pouch rule nor a persistent inventory grant. The consume callback substitutes a successful no-debit return only for the exact spare row and admitted sharpening actor. Normal sharpening uses the native debit. Quest initialization/reset clear old identities. The roll option (bit 14) is independent. Native body +0x3A4 bit 0x40 and +0x3D4 bit 0x10 provide the B/command admission. Native world-input gates and stamina function 0x00B082C0 with argument 150 remain in effect. Body +0x3C4 supplies the stick threshold 0x32; the native heading helper updates body direction before the stock roll request. (QS034)

The historical Q12 test.2 player passed ordinary and unlimited stone recovery, roll cancellation and the adjacent menu entries. Later revisions changed the exact recovery/flash sequence. Q13 never became a separate maintained stage in the feature list. Its saved spare-whetstone bit 13 mirrors the combined bit 4, with either older OFF choice honored on upgrade. (QS001, QS019, QS020)

## Q17 seven-band HUD

The [original battle frame](../battle_hud/frame.md) reaches several panels before the custom gauge. Check the [party row tags](../battle_hud/roster.md) and [typed field groups](../battle_hud/groups.md) at the two banks in QF201 and QF202 when diagnosing a clearance change.

The original quest HUD chooses one of seven battle display instances through 0x010642A4. JPN native selection at 0x00B79EAC reads work +0x293. 28 static/replay cases showed the same panel and palette within each tier for different remaining values. The custom gauge additionally needs current sharpness, active cap and equipped weapon table row. Resolver 0x002EC134 supplies the row to native table 0x00F38B22, comprising seven cumulative u16 endpoints (14-byte stride). Native code at 0x00B540C8 through 0x00B540E8 selects the first endpoint at least the remaining amount. A forced out-of-range index reached unrelated data in an early fixture. The replacement includes bounds and monotonicity checks. (QS041, QS083)

The gauge clips each capacity band to the active cap and then its filled segment to the current value. For endpoints 40, 100, 180, 300, 370, 400, 400, cap 350 and current 265, the capacity spans are 40, 60, 80, 120, 50, 0, 0 and the fills 40, 60, 80, 85, 0, 0, 0. The native weapon and status checks preserve the stock behavior of ranged weapons, unsupported actor types and invalid data.

The maintained JPN HUD root is 0x010647A0. Blade group slot 4, Insect Glaive 5, Horn 12, Charge Blade 14, warning 16 and Gunlance shell 18 are distinct layouts. The callback at 0x00B6C658 wraps the normal HUD updater 0x00B6DF4C. It uses native lookup at 0x00ACE98C and cached/refreshable panes. A valid current pane requires its key, node/data identity and the proper layout ownership. The replacement checks available refresh records before hiding the original sword. The on/off path restores the original pane visibility and guarded offsets under the same binding.

### Placement lessons

Initial designs expanded the original sword while native weapon-specific layouts occupied the same screen region. The research isolated charge-blade shield and phial rows, Gunlance shell colors, Insect Glaive triple extract, Hunting Horn notes and recital states. Authored coordinates alone were insufficient to claim on-screen clearance. Original group transforms, opacity, foreground draw order and live layout bindings determine the visible rectangles. A fixed shift applied each update risked cumulative movement and disabled-state residue. The final wide layout preserves original coordinates, shifts only relevant intersecting components, and restores positions while still owned by that layout. The final 84×16 sword, adjacent region and weapon panels were checked in 174 offline placement cases. The player accepted the final animation and clearance on Insect Glaive, Charge Blade, Switch Axe and Gunlance in JPN test.22. (QS003, QS041, QS043, QS044, QS083)

### Notifications and feedback

Three native sharpness updater callers at 0x00B5410C, 0x00B54148 and 0x00B54170 request messages 0x27, 0x28 and 0x29. The first two are call sites and the third a tail branch. The callback suppresses only the corresponding message with the correct arguments, active player, work and bound visible replacement HUD. If the gauge is disabled or its resources are unavailable, native notices through 0x00AF439C remain. A gain and full notice in one update become one visual recovery animation. (QS042)

The reference research measured GUI animation tracks and authored four new MH4G HUD feedback sprites. Tier drops flash the prior lost color in a separate silhouette, while the permanent blade reflects the present tier. The recovery design flashes the restored region, has separate circle peaks near 8 and 24 units, and rotates a glint through −90° to +90° within the 46-unit event window. The reference's distinct 75-frame polish track had no established link to the maximum notice. Q17 uses the recovery event for a full refill. (QS044, QS083)

## Timing across integrations

| Revision | Sharpness becoming effective and feedback | Evidence |
| --- | --- | --- |
| Stand-alone JPN 1.1.13 | Roll-cancel policy can defer the write until motion end. Test.22 accepted tier-down and recovery animations. | Operator-visible test.22, release-only batching checked offline |
| Modernized 1.2 sync and 1.3 | A short light previews recovery at the early native blade effect with initial ring alpha 85/255. Permanent bands follow the later real sharpness write. | Three linked versions and 12 layout replays |
| Valor Q17 test.2 / START test.3 | Sharpness applies at motion end, and next valid HUD pass pairs ring/flash. | Read-only JPN sample exposed a delay |
| Valor Recovery test.4 and later source | Stock final stroke around motion unit 260 applies sharpness and debit. Valid HUD paints the actual bands first; the native blade flash around unit 274 then starts the HUD ring. | 18 primary cases per 12 layouts and extra pause/interruption/stale controls offline |

In the saved test.3 Gunlance observation, the blade request preceded the actual sharpness change by about 1.45 seconds and the paired event by about 1.49 seconds. A capture initially used the wrong base for motion/frame fields, so those derived values were excluded. Independently validated action, cue and HP/sharpness records established that the held packet outlasted the sharpening pose. The red shell tint at zero sharpness was native. The user requested the earlier effective final-stroke timing. (QS003, QS040)

Recovery test.4 allows the accepted final stroke at 260 to settle once. A roll before success cancels the attempt. A later roll retains the new value. At the native crossing the code lets the stock effect packet keep its attachment/group/location. If a large motion step crosses both thresholds before a HUD pass, it holds the bounded packet and sends it only after the valid band update. Wrong owner, stale generation and action end cancel any unsent packet. Native packet construction/submission use 0x00BF2ED4 and 0x00BEE820 with the manager at 0x01037C24. The source scopes this to one local attempt and never retains the native stack. A real frame-aligned visual verification of this integrated test.4 timing does not appear in the retained records. (QS034, QS040, QS042)

Final JPN 1.1.13 batched writes and skipped inactive feedback tracks. It matched 1,412 gauge updates and 1,056 weapon-panel updates against accepted test.22. Refresh marks fell from 3,436 to 2,018 in that test. Final resource and code changes have offline coverage; the test.22 acceptance remains the actual visible confirmation. No new frame-time measurement or physical-console result is implied by this release. (QS003, QS044)
