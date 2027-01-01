# What actually fits in the box?

Use a scratch character and an isolated reward page. Never infer a successful transfer from a menu closing. Compare the original amount with the sum that reached the box, entered the appraisal queue and stayed on the page.

## Recover the bases

| Field | JPN | USA and EUR | Relative to |
| --- | --- | --- | --- |
| Current character | `+0x58` | `+0x5C` | Save owner |
| Item box | `+0x1B6` | `+0x1BA` | Save owner |
| First item-history word | `+0xF278` | `+0xF27C` | Save owner |
| Primary flag words | `+0xCA0C` | `+0xCA10` | Save owner |
| Linked flag words | `+0xDCE0` | `+0xDCE4` | Save owner |
| Appraisal start | `+0xDC1C` | `+0xE424` | Quest world |
| Appraisal count | `+0xDD48` | `+0xE550` | Quest world |
| Priority item | `+0xEAA0` | `+0xF2A8` | Quest world |

J12-19092 checks the zone exclusion byte before scanning the hunter manager's pointer array at `+0xA98`. The signed count at `+0xAA8` bounds this loop. A usable local player is a separate prerequisite for bulk transfer. Do not confuse the manager, save and quest bases.

## Query, insert, reconcile

1. The native capacity function J12-21785 reads character `+0xF220`. Start at 1,200 and add 100 for each set bit among bits six and seven. J12-21862 accumulates room up to 999. Empty rows contribute 99. Matching ordinary rows contribute 99 minus their signed count. On reaching a matching item with flag `0x40` the query returns zero. An earlier saturation return can end the search first.
2. J12-21865 returns the first matching quantity. It cannot tell whether a later stack has space. J12-21812 passes the current capacity and box address to J12-21788. The latter fills matching stacks first, even if an empty row occurs earlier. The second pass uses empty rows. Compare the returned remainder and the last touched index. The index occupies only the low halfword at the supplied address.
3. J12-21719 sets an item-history bit when the write path calls it. A partial fill of an existing stack followed by exhaustion of space can return a positive remainder without reaching that helper. Check the actual quantities. The first history word is also the capacity word. See [the synthetic two-cell control](checks.md).
4. Some item paths call J12-21732. It sets a primary flag and scans 106 pairs before a zero terminator. A matching key with a nonnegative signed index sets a second bit. JPN has 100 non-placeholder keys. USA and EUR have 101. The pair for key 898 and linked bit zero replaces a placeholder in the Western set. A direct call under both initial bit patterns verified the difference.

## Priority is a separate side effect

J12-18646 receives a result owner and an item ID. The result bits at `+0x1568` index a 43-ID list. A selected bit permits the ranking delegate, which writes only in modes one and five and only for a better list position. An absent current value ranks behind all 43. The order is independent of the numerical ID. Tests included the second bit word and unrecognized IDs. The ranking delegate has a different literal layout in Western programs. Its position inside a larger JPN interval is insufficient evidence to relabel that interval.

See RWF001–008 and RWF017–029 in [the findings](findings.tsv) and [the combination study](../recipes/lookup.md).
