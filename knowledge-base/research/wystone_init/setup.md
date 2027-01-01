# Quest rows and the two Wystone inputs

Start with the actor. Read the body at `+0xE30` and work at `+0xA29C`. The character inventory and the active body table can disagree during setup. A direct way to tell the phases apart is to seed every row with a recognizable pair and inspect the result at each return.

| Routine | JPN | USA | EUR |
| --- | --- | --- | --- |
| Clear and initialize | `0x00B51C5C` | `0x00B68F3C` | `0x00B68F8C` |
| Seed quest rows | `0x00B24878` | `0x00B3BAA4` | `0x00B3BAF4` |
| Reset temporary status | `0x00B2E404` | `0x00B456E4` | `0x00B45734` |

WPF001 clears all 46 four-byte item and quantity pairs at body `+0x236`. It also clears work `+0x293` through `+0x297` and both Wystone sets. The test keeps the two bytes beyond the item range distinct. Its controlled root and memory helpers limit the result to the observed writes and the final owner binding.

WPF002 starts from a populated object. Body `+0x33` selects player `i` in the synthetic session. Read two type halfwords at `+0xDD8 + 4i` and a single level at `+0xDD0 + 2i`. The two work slots get separate types but the **same level**. For a local actor, four keys are copied from session `+0xD42` into body `+0x2F8` and a linked mirror. The other route takes the keys from `+0xDC0 + 4i`. See HSF003 for a later key test.

| Row | Initial behavior |
| --- | --- |
| 0 to 39 | Remove both item and quantity for IDs `0x04D5` through `0x04D8` or `0x0715` through `0x0718` |
| 40 to 43 | Clear all four. For each type 1 through 4 write row `39 + type` with quantity 99 |
| 44 | Set ID `0x0790` and quantity 1. Work `+0x584` becomes 44 and `+0x586` becomes zero |
| 45 | Set ID 87 and quantity 99 |

For level 1 the type is added to `0x04D4`. Every other tested level uses `0x0714` as the base. Type 5 has its own item, `0x06BD`. This routine neither generates that ID in the four rows nor removes it from the first forty. Two identical types address one row. The [later gauge](display.md) still tests each slot.

Example. Slot two of the four-player session has types 4 and 1 with level 2. Read its level at `+0xDD4` and its pair at `+0xDE0`. Expect rows 43 and 40 to contain `0x0718` and `0x0715`. Check both old ID ranges in the first forty slots and the [quest sentinel used by Q12](../qol/04-sharpness.md). Never carry the slot number from a different actor instance.

The 192 setup cases use four actor indices, eight type pairs, three levels and both ownership results. They reach the sharpness initialization call and run the nested [status reset](reset.md). Equipment lookups, the local test, the virtual callback, publication and random branch inputs are controlled. Unsupported levels and repeated types are synthetic boundary cases.
