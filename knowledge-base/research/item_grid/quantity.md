# Room for an item and quantity already held

The menu uses two different searches. Both stop at the first matching ID. The final row in the table is inclusive.

| Search | First slot | Normal last | Expanded last |
| --- | ---: | ---: | ---: |
| Remaining room, type 1 or type 4 other than IDs 124 and 125 | 0 | 31 | 39 |
| Remaining room, other tested items | 8 | 31 | 39 |
| Held count | 0 | 31 | 45 |

The first eight rows are an additional search for the admitted types. An unmatched first bank still leads to slot 8. On a matching row the ordinary room calculation subtracts the signed quantity from the item maximum. Without a match, any hole in the searched range allows that maximum. A full range with no match returns −1. A matching item with flag `0x40` returns 255. In the held search, a miss returns zero and a flagged match also returns 255.

For ID 88 with 98 already held and an offered quantity of 5, the held display has its own value and the status can become 32 because only one unit fits. When the tested search has no available slot, the status becomes 31. In other tested cases it remains at the initial 30. Quantities 1 and 5 use a leading space in the two-column format. The [weapon number](../weapon_hud/numbers.md) uses zero padding.

The tests compare slots 0, 7, 8, 31, 32, 39, 40 and 45 across two search modes. They include overfull synthetic rows. Keep those counterexamples separate from a legitimate inventory. The two displayed values are captured at independent text controls. A displayed number can survive even when the whole transfer is refused.
