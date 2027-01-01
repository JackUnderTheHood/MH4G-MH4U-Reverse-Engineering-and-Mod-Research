# Expanded native Guild Quests (Q22, integrated v1.2.8)

## Design and scope

The final Q22 expands the native temporary Guild Quest list from 50 to 100 and registered list from 10 to 30, using the existing management screens. A fixed read-only QoL row reports availability. The save prefix remains the retail-sized memory window. Expansion lives in a checked private journal, and the quest counter projects the requested page into the game's ten-entry cache. The mod release retains the game's quest record and exchange payload sizes. An earlier page-switching design was superseded by a flat management view. The test-only quest import tool and its hotkey were removed from the final source. (QS054–QS057, QS073, QS074)

Release v1.2.8 includes Q22. The Azahar plugin contains three regional banks. Each Luma plugin targets one region. The historical checkout's earlier standalone feature list ends at Q21, so Q22 evidence comes from the maintained QoL module and the integrated release. The installed hardware package, linked hardware target and physically tested hardware are distinct evidence. The retained module test suite refers to the original linked v1.2.8 qualification images. A later localized same-version release changed the shared Azahar ELF and both Western Luma ELFs. The Japanese Luma ELF is identical. The current release manifest records its own offline rebuild, linked regression and package verification. No new hardware or emulator gameplay accompanied the localized release. (QS003, QS054, QS070, QS073, QS095–QS097)

| Target | Archived linked ELF SHA-256 | Current localized release ELF SHA-256 |
| --- | --- | --- |
| Azahar, universal | `4c2d041a4f73869dd6e100a9278c63b0c1e8f6261ac11422e1232979cdb525a2` | `5bfd2ef4fc33b0ff22bab3144e4c8138ddbdab30c02aef62fc197fe835b1e65c` |
| Luma, JPN | `081ba28bbadda0d023ee9fdb06e8ea467cb9f40e1cb6c62a149025a9582c69c4` | `081ba28bbadda0d023ee9fdb06e8ea467cb9f40e1cb6c62a149025a9582c69c4` |
| Luma, USA | `331fdea3a0eec89c161de1ef02f160041d8beba252d25df4367a13db72db6e6b` | `2148df27f776b7245b298a9b6b00aa988f512f01d0ab2c7fd296314ec9692084` |
| Luma, EUR | `4729c4670683e73d851ae4fac45443095f9327b7b303eed87c828d00e9f3dc03` | `50cc6d75bd40835a56c3f3c23f949e6b4712c989c3602ca808e58179a7b7c377` |

The archived 31-site receipts for each region name these earlier linked ELF hashes. The 39 cold cases per platform and 3,744 mask cases below belong to that retained qualification suite. (QS058–QS066, QS095–QS097)

## Native data and plugin storage

The expanded plugin store contains a header, two 32-bit page-marker words, 100 temporary records and 30 registered records. Each record is 304 bytes (0x130). The retail save spans still cover exactly 50 temporary and 10 registered records. The maintained policy uses native save prefix offsets and fixed global list descriptors, from the character owner object loaded by its shared identity service.

| Field or address | JPN v1.2 | USA v1.1 | EUR v1.1 |
| --- | --- | --- | --- |
| Character temporary prefix offset | +0xCA2E4 | +0xCA2E8 | +0xCA2E8 |
| Character registered prefix offset | +0xDD00 | +0xDD04 | +0xDD04 |
| Temporary list descriptor | 0x0106FD18 | 0x01090B3C | 0x01090B3C |
| Registered list descriptor | 0x0106FCFC | 0x01090B20 | 0x01090B20 |
| Quest information counter UI | 0x0106FFE0 | 0x01090E04 | 0x01090E04 |
| Quest manager singleton slot | 0x00F9FB1C | 0x00FBEFFC | 0x00FBEFFC |
| Existing cache ID resolver | 0x00697D74 | 0x006AE838 | 0x006AE86C |
| Native cache packer | 0x00C055E8 | 0x00C2041C | 0x00C2046C |
| Native receive normalizer | 0x00C08DA8 | 0x00C23E60 | 0x00C23EB0 |

Each address and regional delta in this table is specified in the independent regional source. The archived 31 hooks per region use separate native preimage lists and linked-site evidence from both distribution targets. (QS055–QS063, QS076–QS078)

The record's eight-byte quest identity is at +0x18. A byte at +0x129 serves as the occupancy predicate and participates in level changes. The test fixtures changed +0x129 and +0x12A to level 140 and rare flag 1, respectively, then checked that the changed fields reached the same registered logical row across projection and cold reload. These offset semantics are established by the retained source and tests. The full 304-byte format beyond the reviewed fields remains open. Native receive uses a normalized 0x12E-byte payload before committing the record. No network format expansion is required by the implemented local storage, while real multiplayer exchange remains unverified. (QS055–QS057, QS071, QS091)

A management descriptor has seven words (28 bytes). The reviewed fields are count at +0x08, capacity at +0x0C, two stock selection masks at +0x10 and +0x14, and the current row pointer at +0x18. The native refresh binding checks that the descriptor is the fixed regional temporary/registered descriptor and that its existing row pointer and capacity match the retail character prefix. Only then does it load the expanded view and redirect the descriptor to plugin-owned rows. Status is published only while the descriptor still points to those rows and the expanded capacity. The diagnostic reader atomically observes count and capacity from these fixed fields without traversing a live UI object on the plugin thread. (QS055–QS057)

## Selection, transfer, receive and removal

The original descriptor has two 32-bit selection masks, covering 64 entries. Extending the temporary list to 100 requires two plugin-owned words in addition to the existing pair. For index 0–63 selection stays in the native descriptor masks. For 64–99 it uses the corresponding plugin mask word and bit. Selection/count operations bound by the lesser of descriptor count, capacity and 100. Select All preserves bits beyond the active tail. A selection request outside count/capacity/100 receives no mod selection. A release defect in this area would otherwise show incorrect totals after index 63 or shift inaccessible bits into active rows.

The final tests crossed 104 raw counts (0–100, 101, 255 and 0xFFFFFFFF), capacities 30/100 and three input mask patterns per region/platform, producing 624 cases each, 3,744 overall. Both returned population count and updated bitsets were compared. One-at-a-time entries 49/50, 63/64/65, 95/96 and 99 are explicitly included in the list tests. The native registered list remains limited to 30. (QS066, QS071, QS091)

When submitting a delete or registration, the adapter first checks descriptor ownership, current character identity, maximum count and refresh count equality. It stages pending compacted rows off the active store. Registration from the temporary pool additionally verifies available registered capacity and unique quest IDs. Any rejected entry aborts the staged operation. Successful journal write precedes replacing the active flat store and copying the retail-sized prefixes. The cleared tail becomes empty after success. If no entries change or the storage write fails, existing rows remain active. The linked tests exercised failed deletion, over-capacity registration, transfer across former prefix boundaries and successful reuse. (QS055–QS057, QS091)

Incoming native queries and filters use the expanded identity lookup. A zero result means no matching quest; the failure sentinel lets the native stock path run when the journal identity is unavailable. Duplicate detection checks both temporary and registered groups. An incoming valid record is normalized through the regional native helper then committed. Native expedition generation obtains a bounded scratch draft instead of a pointer past the stock 50-entry prefix. Completion verifies the owner, matching draft index, occupancy and empty destination; only the validated generated record is added. The final release retains these native paths. Its optional 80-quest experimental batch import is absent.

The 31 entry sites jointly cover descriptor refresh, selection rendering, touch and pad input, count/select-all, capacity, delete/register, expedition begin/complete, receive room/duplicate/commit, inbox, native lookup/filter, pinned and registered lookup, board display and pagination. All site words must pass the Shared Adapter native-word check before the feature attaches. An attachment refusal disables any previously attached member of that group and leaves the attempt unsuccessful. These are mod entry hooks into native title code. The [findings index](findings.tsv) specifies exact coordinates across all three regional banks. (QS058–QS063)

## Quest counter and information layout

The native counter has ten IDs, 45100–45109. The next 16 IDs belong to another list. The release keeps the existing ten-slot cache with stride 0x128 and presents the registered quests on an eight-entry page. At 30 quests the page counts are 8/8/8/6. At 17 the counts are 8/8/1. The counter resolver checks that the ten IDs exist, each adjacent slot is exactly 0x128 apart and the retail registered prefix is full before enabling projection. The requested page is sanitized to zero if out of range.

The adapter refreshes the expanded canonical store, saves changed progress and recent rare flags before overwriting the native slots, and fills each slot via the native packer. For a page near the end, the hidden remainder of the ten-slot native cache wraps to valid IDs from the beginning of the registered set. The visible row count remains limited to the current page. Management order remains canonical. Before merging a full projected registered window on reload, all ten eight-byte quest identities are independently resolved into the expanded set, then each updated native record replaces its canonical matching row. This preserves level changes from later pages rather than treating a projection as a newly sorted list. (QS055–QS057, QS091)

The native page replay checked menu-relative fields +0x20 (u16 visible row count), +0x22 (u16 IDs), +0x34 (u16 current page), +0x36 (u16 page count) and +0x164 (list of cache record pointers). Guard words immediately outside the 10-slot cache and the two original save spans remained equal. It exercised all four pages and return from page 3 to management, then a 17-row list across 8/8/1. The observed level-140/rare-1 write to the sixth cache slot on the last page was preserved in logical registered slot 30. (QS091)

The earlier counter layout had limited room for the additional digit in 100. The revised information screen verifies six native text nodes and their positive font sizes (bounded by 20). It aligns the separate separator/numerator relative to the right-aligned denominator, uses a shift of 0.75× measured font size, restores anchors when list order swaps, and only changes X if the computed value differs. This avoids a cumulative alignment offset when moving between temporary and registered entries. (QS076–QS078)

The QoL row is read-only, internal settings item 56, and reports its always-enabled status on the selected locale. It should not be confused with a writable bit mask. The JPN source places it after Q21 in an eight-row-paged native menu. The retained offline layout checks cover both JPN languages and five each in USA and EUR, 12 combinations per platform. The diagnostics view separately reads the actual bound counts and capacity via the packed status word, showing an unavailable group until its native list is open. (QS054, QS079, QS092–QS094)

## Journal, migration and interrupted writes

The native character save keeps the original prefixes. A private journal stores the full 100/30 expanded set with separate character identity and two alternating banks. The synthetic legacy record fixture is 39,568 bytes (0x9A90). It contains a 40-byte header, eight bytes of page metadata and 130×304 bytes of row data.

| Journal offset | Width | Observed field |
| --- | --- | --- |
| +0x00 | u32 | Journal magic 0x31514756 in legacy fixture |
| +0x04 | u32 | Revision |
| +0x08 | u32 | Zero-based character slot. See EXF003 in the [editor guide](../extensions/guild-editor.md) for the later service and replay check of QF377. |
| +0x0C | 24 bytes | Character identity payload |
| +0x24 | u32 | Integrity hash |
| +0x28 | two u32 | Page markers |
| +0x30 | 100×304 bytes | Temporary records |
| +0x76F0 | 30×304 bytes | Registered records |

The tested FNV-1a digest skips the hash word itself at +0x24 through +0x27. The flat store marker is 0x32514E47 followed by its 32-bit complement. The prior page design kept two page indices (<2 for temporary, <3 for registered), and a valid native window could represent a nonzero page. During migration the load path finds the matching native active prefix where possible, puts live rows first, then merges occupied nonduplicate dormant pages. The active flat marker is committed; the next open must not lose rows previously merged into the prefix.

No journal read control authorizes an arbitrary different character. Name/identity drift clears the tracked owner and draft and reloads checked banks. The shared read/write service chooses a valid bank and preserves existing files during rejected writes. A damaged newer bank is bypassed in favor of the older valid bank in the fixture. Both banks invalid or an incorrect character identity cause expansion to fall back to the stock 50/10 descriptors. The tests checked that rejected writes leave original bytes untouched. (QS055–QS057, QS067, QS072, QS091)

There is also a historical interrupted-upgrade recovery check for the accepted 80-record test import. If the player declined the in-game save immediately after import, the old native 50-slot prefix may remain while the expanded journal contains the unanchored new batch. The recovery recognizes the exact earlier batch and live-prefix identity and removes orphaned overflow rather than exposing it as saved progress. This is a migration repair. The experimental import action itself was removed from the release. The original save and matching private journals need to travel together when backing up or upgrading.

## Validation chronology and evidence boundary

The test.5 JPN readback supplied a controlled batch of 80 distinct temporary quests with seven original registered rows. Exact record bytes were compared. The operator selected batch entries 1, 2, 51 and 80 for registration across the old 50/10 limits. The resulting active counts were 76 temporary and 11 registered, all seven original entries survived, and all 80 original batch IDs remained represented. The board's second page exposed entries whose native level/body matched the source (levels 6, 92 and 117). User acceptance of the eleventh registered entry was recorded. After the reported return to title and character reload, all 87 records and their order still matched. The emulator process remained the same; this is same-process reload evidence. Quest departure, clear, multiplayer and physical hardware were not exercised. (QS068)

Twelve cold fixture replays of that database crossed the three regions, list-first versus board-first entry, and initial counter pages 1 or 2. All preserved 76/11 and seven original entries, retained the level-117 later row and blocked repeat import. That is separate offline restart evidence from the same-process Japanese result. (QS069)

The archived v1.2.8 qualification capacity suite ran in both platform builds and independently per region. In each platform 39 cold reload cases covered 49/50/51, 64/65 and 99/100 temporary records; 9/10/11 and 29/30 registered records; and the full combined 100/30. Its synthetic sequences admitted the first 100 distinct records, rejected unique #101, transferred to 30 registered, rejected #31, then refilled deleted final slots after cold reload. The full-state replay compares all 130 native-stride records and checks that guards outside the stock prefixes remain equal. These are byte-level fixture results for the two linked target types. (QS064, QS065, QS071)

Additional cases tested partial historical journal migration, fresh stock-only character, invalid banks, save identity mismatch, an interrupted write and later-page progress writeback. The two target outputs also record 12 locale and three page/diagnostics cases apiece. The source verifier independently checks source/evidence hashes, all regional site counts, removal of the test import function, and the fixed QoL menu ID in each region. The official v1.2.8 release records the 100/30 feature and the absent test import. Full 100/30 live gameplay, cross-process restart persistence, actual hardware and multiplayer exchange remain separate checks. (QS054, QS067, QS070, QS073, QS074, QS091–QS094)
