# Three ways an effect can be registered

Do not use one list as a count for another. The ordinary name route first joins a shared group, then scans its own table. The supplied-resource route joins the group without this second scan.

## Numbered groups

J12-12557 also registers a [type 22 carrier](../projectiles/fallback.md). Its meaning is broader than the original effect-specific name. Group 18 appears in the carrier case and group 20 in the ordinary composite case. For the append path, find the descriptor at group manager +0x14 plus 24 times the group index. Its +0xC points to the head and +0x10 to the tail. Node offsets +0xC and +0x10 point forward and back. The seven-bit group key occupies mask 0x3F8 at node +4. The fresh sentinel is 127. Key width alone gives no storage bound.

The tests reject null and append five distinguishable nodes to each of six groups. They check both directions, the index and preserved bits. They do not exercise concurrent access.

## Membership masks

The active arrays start at group manager +0x624 with stride 28 in the 64-list test. J12-12546 combines the supplied pair with defaults. The tested composite contributes bit 4 even for an empty input. Each of 64 isolated bits is checked. J12-12547 clears the mask and removes the node. Tests with the target first, last and in both middle positions preserve the relative order of three other pointers.

## Effect manager slots

A separate 256-pointer table begins at effect manager +0x1F8. The count at +0x1F4 uses one byte. Four holes and one full-table case are tested with each of five valid names.

| Initial occupied prefix | Result |
| --- | --- |
| 0, 1 or 123 | First unused slot receives the owner and its index is copied to owner +0x214 |
| 255 | Slot 255 is filled and the count wraps to zero |
| 256 with count zero | The call still returns an owner and the table remains full |

J12-21408 clears the indexed pointer and decrements the byte. It assumes a valid occupied slot. Check the pointer, serial and group each time. A zero byte is ambiguous. These controls describe reachability under synthetic pressure and do not measure how often a hunt fills this table.
