# Appearance sets, native equipment presets and persistence

## Native equipment sets and appearance-only slots

Native JPN functions `0x00c003fc` and `0x00c04a60` address the 40 equipment presets, each `0x56` bytes, at character save-block `+0x12602`. Seven halfword equipment indices appear at the beginning in order weapon, chest, arms, waist, legs, head, talisman; decoration storage begins at `+0x2a`. These records select actual inventory, and the native game may replace ordinary decoration words during recall. [AS009]

The initial appearance implementation bound looks to actual items, so two ordinary sets sharing the same helmet intentionally shared its latest appearance. Integration.25 added the JPN recall hook `0x00c030b8` immediately after native copy at `0x00c030b4` and before the subsequent model queue. Its saved registers supply r6, r4 and r7 to the handler; the displaced byte load into r1 and move into r0 are replayed before `0x00c030c0`. Clear or invalid equipment removes active cached bindings. A native recall alone then wrote no additional appearance file. [AS009]

v1.2.8 adds forty appearance-only slots as well as forty independent native-equipment snapshots. The ordinary set continues to use its native equipment indices and decorations; registration captures current donor IDs and pigment independently, deletion clears the corresponding private snapshot, moves swap both saved looks and their tones, and recall verifies exact preset address and current item links. First use seeds all forty snapshots from the current private wardrobe. A set and an appearance-only outfit may refer to different underlying inventory possessions. [AS018, AS022]

## Forty outfits and the fitting room

All forty slots are reachable through five pages of eight, with direction keys, shoulders and native touch regions. Y invokes the native naming keyboard. The upper projection follows the draft. Empty slots start with currently worn appearances. Six ordinary appearance rows (weapon and five armor parts) can open their compatible catalog. A trial previews the donor, A chooses into a private draft, B discards the trial; X resets the selected choice. Save asks for a second confirmation. B from the editor discards the draft. Applying a saved slot is a distinct operation, and deleting a populated slot leaves the worn item mappings intact. The talisman and combat stats are not projected. [AS019]

Each outfit contains five shared armor choices and fourteen weapon choices. The presence mask is vital: a class with no registration leaves its currently worn weapon look untouched, while a registered zero donor expressly clears that weapon look. Adding a different class does not overwrite the other thirteen. For an applied armor slot there must be a compatible actual item; absent slots are skipped, invalid identity or an incompatible record refuses the operation, and a recorded unpaired donor cannot be forced onto an incompatible character. An unowned but otherwise legal donor is valid. Outfit pigment is stored separately from actual armor dye. Draft/model reads do not commit the item banks. [AS018, AS019, AS022]

For each regional title the fitting-room work mapped native routines independently. These are runtime virtual addresses in the corresponding original game image. [AS019, AS025–AS027]

| Role | JPN | USA | EUR |
| --- | --- | --- | --- |
| Set entry | `0x00a3ef64` | `0x00a55d40` | `0x00a55d78` |
| Input | `0x00a5d2f8` | `0x00a74148` | `0x00a7419c` |
| Panel writer | `0x00a66af8` | `0x00a7da10` | `0x00a7da64` |
| Lower grid | `0x0058801c` | `0x0059bda4` | `0x0059bdcc` |
| Upper model | `0x005802e8` | `0x00593f98` | `0x00593fc0` |
| Camera | `0x00a74c50` | `0x00a8bb48` | `0x00a8bb9c` |
| Pigment entry | `0x009e0ab0` | `0x009f7728` | `0x009f7760` |

Two guarded fitting and pigment hooks attach to existing native ownership paths, leaving normal equipment pages in their stock controllers. A per-menu local actor and parameter binding scopes model projection. Changed parts alone go to the model refresh. The historical test.3 editor introduced the 40-slot grid and preview before the seven-action fitting-room iteration in test.4. The test.5 correction moved focus from the grid to native confirmation buttons and stabilized the projected icon tint. Test.6 extended navigation to the native keyboard. [AS019–AS021]

## Per-item wardrobe journal, MTG1 and MTG2

The MTG1 v1 file holds two 45,048-byte banks. The little-endian data is a four-word header, 24-byte name, sex word, 1,500 30-byte item rows and checksum. Each item row records 28 native witness bytes and a halfword donor ID. The latest format MTG2 keeps these fields at the same offsets and extends each bank to 51,048 bytes with an additional 1,500 u32 appearance pigment values. [AS014, AS023]

| Bank field | Offset | Format |
| --- | --- | --- |
| Magic | `0x00` | MTG1 or MTG2 |
| Version | `0x04` | 1 or 2 |
| Slot | `0x08` | 0 through 2 |
| Revision | `0x0c` | Nonzero u32 |
| Name | `0x10` | 24 native bytes |
| Sex | `0x28` | u32 0 or 1 |
| Items | `0x2c` | 1,500 × 30 bytes |
| MTG1 checksum / MTG2 first tone | `0xaff4` | u32 |
| MTG2 checksum | `0xc764` | u32 |

The checksum is FNV-1a over the bytes before the checksum, with multiplier 16,777,619 and offset basis 2,166,136,261. An optimized zero-block path computes the same bytewise hash. The reader checks magic/version/slot/revision/sex/checksum and selects the newest valid bank using signed revision difference with wrap, preserving the first in a tie. A write targets the other bank, advances revision past zero, flushes and reads back fully before publishing. Read/write return status distinguishes absence, complete transfer and error. A corrupt pair is protected. [AS014, AS023, AS024]

The current wardrobe uses one resident profile, scratch bank and donor index rather than three resident copies. Every slot replacement invalidates indexes and observation state. Title preview can borrow the resident bank for reading and must not publish a private save. Six linked paths rotated all three slots with identical names and base records in ten alternating title previews each, preserving disk state. The active profile saves 102,112 static bytes regionally. [AS018, AS023, AS034]

## Outfit book format VLS2

The appearance book uses its own two-bank journal. VLS1 had 1,164-byte banks and contained header, 40 appearance records, 40 equipment snapshots and initialization word. VLS2 uses 5,164 bytes per bank. The layout below is from the composed JPN source, whose size and additions offset are compile-time checked. The Western source independently uses the same bank sizes. [AS019, AS022, AS024]

| Structure | Offset | Representation |
| --- | --- | --- |
| VLS2 header | `0x00` | Magic, revision, zero-based slot, 24-byte name, hash, 40 bytes total |
| Appearance look array | `0x28` | 40 × 14-byte look |
| Equipment snapshot array | `0x258` | 40 × 14-byte look |
| Initialization word | `0x488` | u32 |
| Outfit extensions | `0x48c` | 40 × 80 bytes |
| Preset tones | `0x110c` | 40 × five u32 colors |

Each look holds six halfword donor IDs, a kind byte, and a used byte. Each 80-byte extension holds fourteen u16 weapon donors, a u16 presence mask, a padding halfword, five u32 color values, and fourteen UTF-16 name cells. Its presence mask differentiates an idle weapon class from a deliberate saved reset. The book FNV hash excludes only its four-byte hash field at `+0x24`. A failed readback or wrong character invalidates the available cache. [AS022]

v1.2.8 imports older valid MTG1/VLS1 data only when the new corresponding file is absent. It uses separate `*-transmog-v2-<slot>.bin` and `*-outfits-v2-<slot>.bin` names. Each file has its own alternate banks, slot and identity validation. A damaged new pair does not authorize restoring stale legacy data. Rollback to old code sees the old format and cannot recover changes held only in new files. Normal native saves and sidecar backups should be kept together. [AS019, AS022–AS024]

The earlier test.4 storage replay covered legacy import, corruption handling, 14 weapon classes, 80 saved looks and counterpart mapping. UI checks covered forty slot positions including the last slot, a missing or cleared class, applying, colors, deletion, confirmation, cancellation, naming, foreign actors and repeated hall release. Later historical player feedback reported wearing outfit 40 in test.5. This observation pertains to that test and does not establish every v1.2.8 journal edge on hardware. [AS018–AS021, AS046]
