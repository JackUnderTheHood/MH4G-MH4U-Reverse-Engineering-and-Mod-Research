# Editor and reproducible terrain authoring

## Source selection and interactive edits

The desktop tool builds from C# and WPF on the Windows .NET Framework. It can choose original archives from either a supported unencrypted title tree or an extracted regional RomFS. The reader distinguishes JPN 1.2, USA 1.1 and EUR 1.1 by title and update identity, even when map bytes match. Initial NCCH decoding identified an incorrect backwards compression distance bias: 2 gave three wrong expanded code hashes, while 3 after decrementing the destination gave all three pinned hashes. The region and update guards operate before exporting. (MS002, MS003, MS040)

The early brush followed nonzero face adjacency and used a fixed pre-stroke mesh for picking. This prevents a stationary cursor from drifting as its ground rises. Elapsed-time dabs, bounded time steps and interpolation along fast pointer paths avoid dependence on sample cadence. Smoothing starts from a consistent snapshot. A gesture tracks the maximum influence per site; cancellation restores the complete saved stroke state, including protection and redo. The old assisted clamp repeatedly shrank the center while outer points continued moving, so a ten-second hold could end with less center movement than a two-second hold. Uniform limiting corrected that regression. Later local assistance evaluates the linear displacement contribution of each point and reduces contributions towards a blocking geometric constraint. It retains an independent final shape and export check. (MS003, MS004)

Free sculpt became the default preview mode in 0.3.0 after a near-blocked assisted gesture retained six percent of the requested height and subsequent gestures retained zero. Free sculpt supports a broader project and explicit validation; a separate fit proposal is reviewable and undoable, without erasing the complete edit or altering a protected height. The geometry contract for exporting remains scoped. In the 240-gesture replay, 235 generated nonempty changes and 136 met constraints without a further release-time refit. A separate interactive Windows test exercised mouse, keyboard, IME handling, camera and undo. The 0.4.1 test also picked all 480 screened sites at three angles in both original and edited views. Slope cutaway uses matching draw and hit selection where the ordinary view hides a lower surface. (MS004, MS005, MS006)

## Portable project semantics

The first region-independent sparse project schema records origin title, revision, source ARC hashes, update identity when available, common geometry identity, ordered absolute ground Y values and protected indices, and an edit checksum. A versioned, length-prefixed hash covers the SIS, qualifying MOD headers, materials, draw and bound spans, stream bytes and ordered SBC spans. The source digest guards all bytes omitted from the common subset. The m01a01 common geometry digest matched JPN, USA and EUR, but hundreds of region-dependent bytes remained in the source members. Each region rebuilds with its own archives and checks the resolved positions. The edit checksum identifies the serialized fields and supplies no author authentication. (MS003)

Earlier project schemas remain readable. The current desktop uses four artifact classes carrying authoring data:

| Extension | Scope |
| --- | --- |
| .terrain | Sparse heights, protection masks and source identity |
| .mhfield | Steppe multi-room grade and design version, selected lighting and placement rules |
| .mhice | Frozen Seaway grade, lighting and placement base |
| .mhset | Selected room set, shape, lighting and companion placement base |

Old named design recipes preserve their geometry until explicitly upgraded; an upgraded copy is distinguishable from the original plan. The versioned 0.7.7/0.7.8 test opened the earlier field plan, exported its regional data, upgraded a copy and exported the earlier data again. The appropriate archive and placement results matched each phase. The 0.8.0 tests likewise verified older lighting-disabled plans and zero-strength behavior. (MS014, MS015, MS016, MS040)

## Authoring and verification

The current migration retains editor 0.12.4 plus source overlays for editor 0.12.2 and 0.12.3, and an optional 0.12.5 Pond compiler. Later Vista, Terrace and Meadow authoring tools operate from identified predecessor masters. A fresh executable may have a different own hash; export qualification compares resulting files to the historical data. The tool stages in a fresh output tree, qualifies each selected region before completion, verifies its ZIP and manifest and treats an unfinished staging directory as incomplete. (MS040, MS041)

The 0.12.2 initial 47-route selection combines 41 Combined resources and nine Steppe resources, giving ownership of the overlapping three actor archives to Combined. The next web-restoration step replaces eight resources and returns two rooms to their original visuals, reducing the approved route list to 45. The replay distinguishes the full prior-comparison delta from the eight-resource active-route delta. The successor chain is Dunes 0.12.3, Ford 0.12.4, Pond 0.12.5, Vista 0.12.6, Terrace 0.12.7 and Meadow 0.12.8. Vista builds from Pond; Terrace needs both Pond and Vista; Meadow needs Terrace. Only the Meadow room itself differs from the preceding complete master. (MS041, MS042, MS047, MS048, MS049)

Recorded migration tests include a fresh build of all three historical desktop versions and authoring tools, 24 asset-free desktop checks, seven standard-library regional transfer tests and 132,555 full private-input desktop assertions. A focused 50,791-assertion pass tested a subset of those checks, so the counts are not additive. Original fixture comparisons included exact regional replay of the initial 47-resource masters, all nine web-restoration ZIPs, the Dunes through Meadow inventories and 270 final file copies across three editions and two platforms. Separate archive reconstruction and original-source tests cover headers, untouched members, relative placement and rollback. Software renderer tests measure the editor and are independent of a player's actual scene. The earlier path-length failure in a lighting export was resolved using a shorter staging path and remains an environmental test limit. (MS040, MS041, MS047)
