# Monster ownership, identity and lifecycle

## Shared manager and class structure

The Japanese v1.2 manager root is the pointer at 0x00F12214. Use M for the current manager, O for a monster owner retrieved from its slot and S for the state pointer read from O+0xE28. Common constructor 0x0093F6A4 initially installs S at O+0xE30, but subsequent readers use the pointer field. Every object access must be associated with the correct instance lifetime. Class-specific fields may overlap another class's state layout.

| Base and offset | Structure | Interpretation |
| --- | --- | --- |
| M+0x18 | 32 consecutive four-byte slots | Owner pointers, null or populated |
| M+0x98 | 32-bit count | Populated count, independent of lifetime |
| O+0x00 | 32-bit pointer | Derived class table |
| O+0xE28 | 32-bit pointer | Current state base S |
| S+0x140 | byte | Common active state |
| S+0x143 | byte | Lifecycle stage |
| S+0x1C0 | byte | Raw factory selector |
| S+0x1C1 | byte | Constructor secondary value, meaning unknown |
| S+0x1C2 | byte | Manager roster index |
| S+0x1C4 | halfword | Constructor key, uniqueness unproved |

The factory at 0x006797C0 enumerates 124 raw selector values (0x00–0x7B), with 68 switch targets and 56 actual constructor/derived-table families. The saved census follows successful allocation branches. Allocation requests fall into three sizes, 120 occurrences of 0x8D90, three of 0x8DE8 and one of 0x8D88. These arguments help identify allocations. The 56 surveyed table neighborhoods each span 0x184 bytes, yielding 5,432 slots. Of 4,760 nonzero values, 1,323 match indexed entries and 3,437 point inside indexed function extents. The latter contain 691 distinct targets whose actual entry boundaries matter. Among 56 families, slots +0xBC (notification), +0xC0 (observed update), +0xCC (query) and +0x108 (ecology decision) have 56, 48, 55 and 33 distinct targets. Each role rests on call-site evidence. (IS001–IS003, IS005)

## Species naming and partner exceptions

The native key table at 0x00EDC628 has 123 non-null entries and 110 unique resource-key strings. Several raw selectors share a resource. The original census confirmed raw 0x17 Najarala and standard Seltas/Seltas Queen raw 0x19/0x1A with captured selector evidence. It retained 0x01 Rathian and 0x28/0x29 Gravios/Black Gravios at B-grade and 0x02 Rathalos as a naming candidate. Raw 0x00 has a null resource key. Raw 0x41/0x42 shared the class observed for a historical small actor, with neither raw value recorded in that sample. The later Q19 resource study adds additional names for individual selectors (see [small-monster study](small-monsters.md)).

For the [partner links](../partners/pairs.md), read a second pointer P from O+0x8D88. The Seltas family uses P+0x50 and the Queen family uses P+0. The first register assigned these positions to S. Separate allocations and write guards rule out that reading for the tested paths. The native partner predicates include raw 0x5E/0x5F. These fields require family-specific interpretation. A later private exclusion experiment tested the standard pair in play and related variant combinations in an offline helper. (IS002, IS003, IS014, IS025)

## Factory publication and removal

The factory finds the first empty slot, allocates and constructs the owner, and publishes it at 0x00679AB0. It then increments M+0x98. Direct lookup at 0x00679168 has a signed upper-bound test at 32. A caller-facing roster contract needs explicitly nonnegative indices too.

The lifecycle audit retained 200 literal stores involving +0x140 or +0x143. It proved the state base S for eight and left 192 unqualified offset collisions. Known writers establish constructor active initialization, active clearing at 0x009363E4, stage initialization at 0x00937DF8, three conditional zero-to-one stage transitions and an increment at 0x00674014. Cleanup predicate 0x00900E48 is true when S+0x140 is zero or S+0x143 is at least two. Its false result admits the specific cleanup pass. The predicate reads no HP.

A bounded removal begins in 0x00676CC8. Virtual +0xD4 can run before the removal call at 0x00676DE8. Routine 0x0067AA68 loads the slot owner at 0x0067AB44, invokes its virtual +0x40 and clears the slot at 0x0067AB60. Finally, 0x0067AB6C decrements the count. The callback can mutate state, requiring revalidation before attribution. The bulk cleanup path at 0x00678FF8 is another structural entry.

| Identity event | Reliable interpretation |
| --- | --- |
| Validated publication | New roster occupancy with current tuple and generation |
| Deactivation | Active byte cleared, cause unknown |
| Pre-removal callback | Copy current identity and retain phase |
| Clear commit | Validated structural removal |
| Replacement | New logical generation even if the allocator reuses an address |

A count, address, script cursor or fixed slot ID alone cannot distinguish incarnations. Task and scene transitions invalidate retained pointers. Death may leave an actor published, capture can occur above zero HP and scene cleanup removes living actors. Cause-specific native events remain unproved. (IS001, IS004–IS006, IS016, IS017)

## Quest and scene boundaries

Four direct factory callers were indexed in September. Resource loading, common post-construction initialization and the exceptional scene D branch have structural records. Connecting a quest spawn or replacement schedule to factory arguments requires matching quest resources and instance identity. Dynamic allocation reuse is consequential: later Q19 tests saw a small actor retire, return using the same address and key, and fail to enter a second mod attempt until publication-specific cleanup was added. This confirms the importance of native re-publication for the tested small-actor policy. Network authority and general cause-specific removal remain unknown. (IS001, IS017, IS036–IS039)
