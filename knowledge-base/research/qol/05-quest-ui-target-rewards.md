# Quest board, intro videos, large-monster targeting and rewards (Q14, Q16, Q20, Q21)

## Q14 Advanced quest rotation

The native JPN hub rotation table contains 84 records matching Advanced quest titles in the checked quest resource: 8 low-rank, 36 high-rank and 40 G-rank. The hook at 0x00A02578 lies after native progress eligibility. It replays a CMP against the native rotation value and sets only that predicate to zero for a listed Advanced quest with the switch enabled. A binary search bounds the checked ID set. Other quests, village queries and earlier native progress rejections retain their normal results. (QS003, QS037)

Offline ARM replays covered 3,888 full quest queries and 108 board-filter slices with modeled progress/rotation. Three guard faults withheld only Q14; the existing 94 historical hooks remained available. JPN 1.1.9 Q15 test.1 gameplay was accepted by the user. The user saw 8 low, 19 high and 29 G. A replay of the captured progress admitted 8 low, 36 high and 29 G, including high-rank counts 4/13/19 for the three ranks and 7/5/17 for G1/G2/G3. Eleven G3 entries were rejected before the rotation check. These are different observed and replay quantities; the high-rank visible count is not proof of every entry in the stored rotation table. Rank and progress restrictions remain part of the native flow. (QS001, QS003)

## Q16 native START skip

The native JPN event demo loader at 0x0019C5A0 chooses quest intro assets. The touchscreen SKIP dispatcher at 0x0028C44C calls the request helper at 0x001A1D70. The mod attaches at the native request-byte read 0x0019E024, after the original playback and skip eligibility checks. The accepted singleton is at 0x00F96A18 and game-control +0x2B must be 1. The pending skip request uses demo +0x18. The native helper requires active state and at least 70 remaining timeline ticks. (QS003, QS038)

Input root 0x01037C4C supplies the lower-level pad press edge at +0x94 with bit 3 for START. An earlier retained current-state note named this the logical remapped pad, while the maintained implementation identifies the edge before the higher-level remapping. The safe observation is the fixed singleton and bit tested by the source. The helper remains native and the game advances to its ending state. The touch skip, non-skippable videos and ordinary START menus retain their paths.

74 offline input/skip cases included native finish replay with modeled camera/animation objects. A Japanese user reported two successful intro skips on combined 1.1.9 Q15 test.1. The saved read-only observation found the switch on, demo phase 0, request and transition bytes set to 1, and the cursor at end 4,890. The player observation establishes the two input trials. The retained memory state corroborates the latest one rather than counting both. (QS003)

## Q20 R3 Target Cycle

R3 is mapped to Azahar Debug, whose input mask is 0x1000. This mod uses two native JPN sites, the target maintenance panel mode at 0x00B7E5F4 and the target transaction at 0x00B771AC. A press edge is recorded at the first site for the local hunter. Native target maintenance can run in mode 1 with the touch panel disabled. The existing intermediate gates are retained. At the second site the mod supplies just the two native request bytes at battle HUD +0x274 and +0x275. The native camera code owns the selected target, sound, L behavior and identity updates. (QS050, QS051)

The camera root is 0x01037C1C, current selected ID at camera +0xED5. World zone root 0x00F976B8 and +0xC90 identify the hunter area. Candidate monsters come through 0x00BE9AC4. The native HUD candidate flags +0x26E/+0x26F, monster state +0x14C area, +0x3E8 signed HP, and native target admission predicates constrain eligibility. The algorithm alternates among up to two current targets and no selection. An empty roster leaves the original target flow in control.

Early investigation reviewed 508 built-in quest records and found no third simultaneous row in one wave; one example identified a later replacement. No general proof of every multiplayer/quest target configuration follows from that scan. The native request pair is the currently supported interface.

A saved JPN test.2 observation initially found known bit 23 explicitly OFF and stock words at both sites. After the operator enabled Q20, input 0x1000 was observed, the request pair became [1,0] and camera ID changed 0→1. Selection stayed on release and later L input. The revision-55 checksum matched the enabled record. Replay of revisions 51, 52 and 55 reproduced the saved setting. The source of the earlier OFF choice remained unknown. Test.3 migration now treats the exact low-30-known mask 0x00FFFFFF as a pre-pair record: it clears known bit 23 before applying the first-use default while preserving a later explicit OFF when both bits 23 and 24 are known. (QS019, QS050, QS051, QS080)

The target feature has affirmative single-target state evidence and offline two-target, roster replacement and hook refusal controls. Visible camera movement, a full process restart with that switch, live two-target cycling, Western gameplay and hardware are still open. (QS003, QS051)

## Q21 Send All to Item Box

The native result screen exposes two ordinary grid kinds, basic and additional rewards. The feature builds a fixed five-row menu from the game's existing three- and two-row layouts. Send All to Item Box is first, then Take Items, Send to Box, Sell and Finish, and Finish. The four nonempty actions participate in navigation; Finish is disabled until native grid-empty state allows it. A partially accepted transfer retains the leftover on the same page, and the original manual actions remain available. Appraisal and unrelated reward screens keep their original menu. (QS001, QS040, QS050)

The maintained JPN result path uses six hook sites, after test.3 added the separate reset/paint distinction. Its view state carries a current result owner, reward kind, bulk selection, layout readiness and geometry ownership. The selected reward grid has 48 four-byte cells from result +0x4A for basic or +0x10A for additional. Item ID is u16, quantity is signed 16-bit. An action is admitted only after the native A/nonempty/top-level checks and the custom row and layout checks. The save root is 0x00FB02A8. Q21 calls native storage capacity helper 0x00C02CE8, room check 0x00C0570C and native insertion 0x00C03D28. It writes remaining count and clears the source ID only when no count remains. It uses the native item acquisition and completion helpers. (QS050)

A special item metadata flag (entry stride 20, byte +0x02 bit 0x10 in the JPN table at 0x00EE2C04) requires the existing appraisal staging path at 0x00AA8B40. The world queue starts at +0xDC1C and has a cursor at +0xDD48 in the JPN version. The mod verifies a count at most 150 and available queue room before calling that native route. Western save and appraisal offsets differ and were checked in their regional link fixtures. This path retains the native appraisal transaction for flagged items encountered by the supported ordinary grids, while the separate appraisal screens remain outside the bulk UI. (QS003, QS050)

The original four-action design scrolled through three rows. Test.3 made all five visible. The extension moved the lower group and increased background bounds from 77 to 113 units. It displaced the ui012_g_time parent by 36 layout units with backing and digits. The native builder restores these positions at the next menu. The movement hook calls the native 0x00B69DA4 cursor helper on four eligible row positions. The empty-grid branch allows the dimmed Finish row to become the only selectable action. It still requires confirmation.

The early captured Chinese label was Send All to Box. Later v1.2.7 captions use Send All to Item Box. The screenshot of the tested five-row layout shows all options and a separate countdown strip reading 167. The source region for this screenshot was unspecified, so it cannot supply regional acceptance. (QS001, QS040)

### Transfers and evidence

The JPN Q21 test.2 saved a native inventory comparison over 1,200 item-box cells. The basic reward page had 39 units in 11 cells, while the additional page had one shell. Both grids cleared after their bulk transfers. Eight item-type totals matched and there were no unrelated quantity changes. A separate settled read corroborated the same totals. The user did not test full storage, a save reload or appraisal. (QS052)

The EUR test.2 cleared 16 first-page cells and total quantities for nine item types increased exactly as expected over 1,400 item-box slots. Two IDs moved from 99 to 100 with separate 99 and 1 stacks. Occupancy rose from 1,004 to 1,006. The additional page and appraisal were absent. (QS053)

Test.2 used two Q20 and five Q21 hooks, with 24 ordinary native-transfer comparisons plus partial/full-room, appraisal, settings and refusal fixtures. Test.3 used two target and six reward sites, 12 language layouts and explicit empty/partial/native timer/row-selection controls. The early test.3 menu screenshot and the inventory counts from test.2 are distinct acceptance evidence. A real full Item Box, save reload and all three physical console versions were not exercised. (QS003, QS040, QS050)

The [address index](findings.tsv) contains the final linked regional hook coordinates used by these features and the JPN native objects/functions supporting their observed behavior.
