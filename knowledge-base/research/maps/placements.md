# Room travel and actor placement

## Room exits, arrivals and vertical movement

The resource reader and the regional replay identify ordinary SIS revision 6 independently of the scene meshes. A default position starts at file +8. At +24 a sequence of four count-prefixed arrays has strides of 28, 28, 20 and 24 bytes. The second and third arrays are exits and arrivals. Position is at each record +4, tag at +16 and peer room at +17. An arrival also returns the halfword at +18. An exit includes radius and full height at +20/+24. The native loader copies the original 16-byte default placement to resource +0x6C. Array counts go to +0x80 + 20 per section, pointers to +0x8C + 20 per section and decoded position/parameter words to record +8. The first file float is converted into the record's integer switch word at +4. The test manager's SIS array begins at +0x34C with each room pointer four bytes apart. (MS037, MS038)

| Entry | JPN | USA | EUR |
| --- | --- | --- | --- |
| SIS loader | 0x002EB154 | 0x002EFF34 | 0x002EFF54 |
| Arrival resolver | 0x002EACA8 | 0x002EFA88 | 0x002EFAA8 |
| Exit predicate I | 0x006AF050 | 0x006C5844 | 0x006C5878 |
| Exit predicate II | 0x006AF938 | 0x006C612C | 0x006C6160 |

The CPU harness installs an actual SIS and supplies a manager, switch mask, point and return addresses. Both reviewed exit predicates load a half-height factor of 0.5. It compares matching tag and destination, points just inside/outside radius and height boundaries and a zero manager switch mask. Night Dunes 03 has a separate conditional exit to peer 11 in the second path: with the specified synthetic state fields the result matches the first predicate, while controls with another kind or short field are refused. Actual quest gate state and scene-transition timing remain outside the replay. (MS038, MS039)

After a terrain change, a gate center can sit far outside the walked floor. Ordinary approach fitting evaluates the local floor displacement near an inward threshold, preserving the shape and radius of the trigger. Paired arrivals preserve their own support-relative clearance. High passages, falls and other independently supported surfaces require local handling. Moving both ends of a high camera zone by the same offset preserves its stored interval. The editor recognizes SCD revision 19, with count at +20, records of 40 bytes starting at +40 and the two translated vertical words at record +32/+36. (MS037)

The five-map 0.10.0 review tracked 86 arrivals and 90 exits. There were 1,380 passing stock and edited floor approaches among 1,540 measured examples. Eight elevated connections were treated separately; 86 elevated exit points retained their peer and tag even where ordinary floor queries pass through special helper faces. Thirteen exits lacked a paired lane measurement. Normal travel also requires both rooms' own coordinates; the bridge and Heaven's Mount approach revisions kept neighboring rooms untouched while fitting the altered mouth. (MS017, MS020, MS023)

## Gathering ranges

Raising the Steppe 04/07 floors in the 0.5.1 design left the original gathering positions in the stage. The 0.6.0 study isolated the two lookup predicates and supplied the support's Y at each original XZ. On the old pair 10 of 13 and 7 of 14 locations remained in their respective volumes. Using source coordinates with the newer 0.6.0 ground dropped those to 9/13 and 0/14; support-relative synchronization restored both to complete center coverage under the supplied conditions. A separate control changed only 25 IPS Y values while retaining the exact earlier terrain. (MS010)

The IPS layout identified resource version 0x2003 and a 52-byte header. Resource +0x64 stores its backing pointer, +0x68 the area count, and file section offsets at +24 and +40 resolve to +0x7C and +0x88. Fixed rows are 36 bytes with XYZ at +4, radius +16 and full height +20. Group location rows are 28 bytes with XYZ at +0, radius +12 and full height +16. Each area's section-relative offset is resolved before selecting a location. A six-byte group option is weighted in a separate path. IPL reward resources keep their original bytes; no actual item selection was asserted. (MS010)

| Function | JPN | USA | EUR |
| --- | --- | --- | --- |
| IPS loader | 0x0023AD38 | 0x0023DFA0 | 0x0023DFA0 |
| Fixed accessor | 0x0023AC28 | 0x0023DE90 | 0x0023DE90 |
| Fixed record copy | 0x005A0080 | 0x005B9D34 | 0x005B9D5C |
| Group record copy | 0x0059F854 | 0x005B9508 | 0x005B9530 |
| First lookup | 0x0059F8FC | 0x005B95B0 | 0x005B95D8 |
| Second lookup | 0x005A0A78 | 0x005BA72C | 0x005BA754 |

Both copy paths write XYZ to the runtime record at +0x34 and radius/height to +0x4C/+0x50. The [list head](../field_checks/gathering.md) at manager +0x4A1C follows 128 slots of 148 bytes. The [grouped choice](../field_checks/choices.md) checks the cumulative weight with an inclusive boundary. The finite input predicate admits Y from the lower half-height bound inclusively to the upper bound exclusively and squared XZ distance at most radius squared. Both literal-boundary measurements matched those inequalities. In an early fixture an empty eligibility state mask rejected a centered query. Additional tests varied mask, room, record state at +0x19/+0x30/+0x78 and item reference. A matching location can still be unavailable during a particular quest. (MS010)

Selecting the highest edited floor everywhere would move some bridge-under and air-relative positions to the wrong layer. The editor follows the original support, including selected local transforms for platform-related markers; one Area 09 reference lacked a verified support and retained its source position. Narrow western-wall range witnesses in 07 illustrate the difference between a center and an accessible point. At gauge radius 74 there were 115 qualifying rows near the eastern limit of the interaction circle, at 82 there were 29 and at 84 none. Those radii were probing assumptions. No native hunter body radius or prompt was measured. (MS010)

## Monsters, spawns and movement references

The built-in quest archive review reads 207 and 301 unique members, resource type 0x1BBFD18E, v005. The first table's stage byte lies at file +0xC4. Large groups use the list at +0x28; small phases and groups use +0x2C; weighted invasions start four bytes into the +0x30 table. Ordinary and invasion row strides are 40 and 44 bytes. Species is at +0, area at +9, mode +0x0A and position +0x10. Mode 7 may override placement; the early Steppe selection did not include it. Repeated table offsets are visited once to avoid writing one logical row multiple times. For EMD type 0x0A0E48D4, the table at +0x48 contains eight-byte map records, sixteen-byte area records and arrays of XYZ floats. The area record's count is at +1 and its position offset at +4. Shared lists that need different coordinates for different stages can be split with an independently verified pointer relocation and appended range. (MS011, MS020)

JPN selected large rows are read at 0x006A53A0; small phases enter at 0x006A5860 and 0x00677060. The selected packet consumer at 0x00907B8C copies position to actor state +0x198. Indexed targets pass through 0x0091FFCC and 0x00673524; default destination selectors use 0x00919B68 and 0x00929544. The proposed position reaches +0x150 through 0x00902258. These are isolated selected-row or selector paths rather than an entire monster factory. (MS011)

For the four-room Steppe revision, 44 of 47 large rows in 04 were already over 100 units below the 0.6.0 floor; all 47 would be 285–1,265 below the subsequently raised terrace without placement changes. Conversely, the eleven Area 08 rows would be above lowered ground by 153–813 units. The synchronized table revision changes 1,430 of 1,559 records in the four rooms, including 65 large and invasion rows, 693 small/prop rows and 801 indexed records under review. Indexed records may describe movement targets. Some aerial and intentionally buried placements preserve their offsets. No selected quest large rows start in 07, but monsters can visit it later. (MS011, MS012)

The regional floor replays loaded original native SBC code and one controlled floor at a time:

| Entry | JPN | USA | EUR |
| --- | --- | --- | --- |
| SBC load | 0x0015F5F8 | 0x00160248 | 0x00160248 |
| Primary query | 0x002B3B94 | 0x002BB288 | 0x002BB2A8 |
| Alternate query | 0x002B3610 | 0x002BAD04 | 0x002BAD24 |
| Alternate actor call | 0x008FF6BC | 0x00915E5C | 0x00915E94 |

The primary test originates 100 units above the supplied coordinates. In the alternate fragment the actor state comes through +0xE28, position is at state +0x198 and room at +0x14C; it raises Y by 100 internally. It keeps the input Y on a miss and preserves XZ. The complete sample had 1,557 primary and 1,553 alternate hits of 1,559 per title, with no coordinate missing both. All eight individual layer misses also occur in the original. The calls do not establish which floor an actor uses in gameplay. (MS012)

### Requests for nest and travel

The JPN shared low-health predicate at 0x009277A4 (USA 0x0093E074, EUR 0x0093E0AC) compares the two fields at +0x3E8/+0x3EC and sets request and destination fields +0x1F3/+0x1F4 in the tested branch. Low health, healthy and already-present controls are distinct. An early Steppe test found only normal Seltas among the checked ID set requests 07 under those inputs. Its selected two wall-related commands reach mode 5/submode 8 and position indices 8 or 9. The JPN target resolver 0x009241AC leads to the EMD list reader. Two translated values preserve their local wall offset. That does not identify which target a running actor selects. (MS013, MS020)

A later player report concerned excessive flying height during Seltas' ordinary 07 to 08 departure. The 0.12.0 optional flight companion isolated shared per-room altitude values. Grouping by distinct support footprints avoids weighting repeated quest rows. The solver uses supported floor shifts, bounds the inherited clearance against obstacle/actor envelopes and suppresses insufficient or conflicting proposals. The table is a sequence of 24-byte entries, with Y at +12, copied to manager +0x154. In the examined images the height getter reads manager +0x160 + 24 times the mapped room. The separate optional companion modifies selected program data words; the regular final terrain master carries the map and placement resources and does not include that optional flight edit. (MS024, MS048)

| Entry | JPN | USA | EUR |
| --- | --- | --- | --- |
| Height getter | 0x006AC060 | 0x006C2854 | 0x006C2888 |
| Steppe table | 0x00CCE940 | 0x00CED78C | 0x00CED78C |
| 07 height | 0x00CCE9F4 | 0x00CED840 | 0x00CED840 |
| 08 height | 0x00CCEA0C | 0x00CED858 | 0x00CED858 |

The isolated source/destination value matrix kept EMD and commands constant. A changed 07 field moved the departure command from 22,000 to 20,288 while the destination command stayed 10,000; changing 08 alone moved the aligned destination to 9,631. A later archived JPN round trip recorded source H − 1,000 hover values 17,288 and 8,631, with the supplied command H + 2,000. In the tested em025 mode-9 windows the departure helper at 0x007637D4 clamps to local ground plus 2,000, then later actions use planar direction. The midpoint alignment path 0x00910F74 rewrites destination Y via 0x00911140. Descent at 0x00761474 ended at destination floor + 300. The observed trajectory uses room-local positions and the captured actor origin, with no corresponding stock trajectory or direct foot-contact measure. The controlled command-Y-only perturbation did not change those hover/descent outcomes. (MS024, MS025)

## Other local movement sources and event lists

The moving-sand review separated SAI resource type 0x2A8800EE from same-named SIS. SAI version 7 has a count at +8 and 26-byte entries from +12. A fixture with active keys 20–28 moved in mode 9; the night 07 table used keys 20–26 and mode 8. Retiring the contact keys by assigning values below 20 left the original direction, speed, center and other fields unchanged. All 1,542 edited checks per title gave zero displacement with no active mode, including a refresh from a previously active state. Visual dust, animation events and other movement sources still require independent observation. (MS019)

Quest event-list state also matters when an actor appears after an item pickup or delivery. The JPN initializer at 0x0069268C copies the two threshold structures from quest +0x64 and +0x6C into manager +0xAD88; western revisions use +0xAD8C. The positive inventory event reaches type 2 and the delivery tail type 4. The event handler at 0x00695574 updates pending list byte +0xAD0D. The later comparison at 0x006A4F7C copies it to active byte +0xAD0C and calls selected-list registration. Eleven item-triggered quests supplied 65 distinct list-state checks per region. For the ordinary Steppe egg quest, a pickup selects the second list without the rock pair, while the first delivery selects the third list with the pair. Alternative item, zero, negative and gold-item controls did not trigger the same transitions. Original and edited inputs agree at each exercised state. Inventory transaction, networking, old-list teardown and visibility timing were not executed by the fixture. (MS025, MS050)

The 0.10.3 gathering and floor repair further separated an accepted query from an accessible interaction. Volcanic 09's F2 already returned 65 of 65 selector hits. Moving its interaction center inward by changing one X word in IPS (36 units) preserved its radius and half-height. At the reviewed 74-by-220 wall clearance gauge, a straight-path screen gained 743 endpoints from zero. The archived review accounted for 391 gathering references with at least one matching location and preserved 1,797 tested reward reference results. A related secondary-floor repair split six selected meshes, adding 23 vertices and 46 triangles while moving no original vertex. The intermediate 0.10.2 candidate reduced actor-height flags by 15 but left 12 and worsened five neighboring records; the subsequent 0.10.3 replay included those missing interior samples and additional locations. This does not measure a hunter's actual mining swing. (MS022)

The 0.10.3 report also retained a prior player confirmation of gathering in Steppe 07, whose resources were unchanged in that repair. It did not establish availability or collection at every site or at every quest state. (MS022)
