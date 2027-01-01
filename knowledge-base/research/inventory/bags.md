# Actor pouch and saved pouch

One row is a little-endian key followed by a halfword amount. J12-21772 receives a base, a count and a signed delta. The two callers pass different banks.

| Base supplied by the caller | First eight | Ordinary bank | Duplicate test |
| --- | --- | --- | --- |
| Actor body | +0x236 | +0x256, 32 rows | First ID found below eight wins for category 1 or 4 |
| Character inside the manager | +0xCAF4 | +0xCB14, 24 rows | J12-21731 searches the later bank first for these categories |

Find the character at manager +0x58 on JPN and +0x5C on USA and EUR. J12-21824 already expects this character pointer. The history words start at character +0xF220. This explains the manager-relative [history and capacity view](../rewards/box.md). The actor pouch is a separate allocation. The 46-position ID scan spans more than 8 + 32 slots.

## Delta results

| R0 | Ordinary outcome |
| --- | --- |
| 0 | Filled an empty slot |
| 1 | Updated a positive amount within the limit |
| 2 | Positive result above the cap, clamped |
| 3 | Positive addition to an already full stack, writes the cap |
| 4 | Exhausted a stack and cleared its key |
| 5 | No insertable or removable row |
| 7 | Rejected key zero or 0x790 |

The last stack argument overrides the limit. Zero selects definition byte +3 at a 20-byte stride. History is requested separately and is skipped on 4, 5 and 7. The short range can pass a failure to a second attempt. A malformed zero-count row that still has its key can lead to ordinary insertion in a different empty slot.

## Special negative updates

For the eight type 1–4 IDs in [gates](gates.md), the negative path reads one of four rows **after** the supplied span. It checks the signed quantity and subtracts one when positive, even with delta −7. It does not compare the trailing key. Type 5 scans all four keys for 0x6BD and decrements every matching halfword. A synthetic zero wraps to 0xFFFF. Both paths return 1 and bypass the ordinary history call. These are contracts for the observed callers. Do not invoke a helper on an isolated bank without the storage its key requires.

The [script](../../tools/inventory_probes.py) checks all ordinary result classes, boundary searches and a duplicate between banks. The item box has its own [capacity and insertion rules](../rewards/box.md). A synthetic actor write does not exercise persistence.
