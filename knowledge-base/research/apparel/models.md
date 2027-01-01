# Register a model and update its visibility bits

`J12-19270` receives an actor, a slot, setup input and a switch. It returns early for unsigned slots 7 and above. Slot zero uses the actor. Slots 1–6 use `body + 0x700 + (slot − 1) × 0xE28`. The earlier GF158 gives the location. This routine also calls virtual setup at `+0x58` and, on the extra slots, links the actor through `+0x48`. It writes setup state and dispatches colors. Treat it as a mutating call.

| Slot | Additional checks before channel 2 |
| --- | --- |
| 0–4 | Use the active 28-byte record starting at body `+0x70`. Set channel 3 and check the relic material option. |
| 5 | Refresh the visibility masks and send body `+0x3C` to channel 1. |
| 6 | Update the selected detail, refresh both masks and send a pair of quarter-step offsets to channel 0. |

## Regional counterexample

For slot one, begin with visibility byte `0xA4`. A hit replaces bit 2 with bit 1, producing `0xA2`. The replay varies the adjacent keys, both sex values, the setup switch and four actor modes.

| Key | Sex byte | JPN | USA and EUR |
| --- | --- | --- | --- |
| `0x236` | 0 | Hit | Hit |
| `0x236` | 1 | Miss | Miss |
| `0x238` | 0 or 1 | Hit | Hit |
| `0x246` | 0 | Miss | Miss |
| `0x246` | 1 | Miss | Hit |

The extra path moves the five-way branch table from function `+0x258` to `+0x270`. Its color reader call moves from `+0x2E0` to `+0x2F8`. Check these individual sites. An entry correspondence does not preserve internal offsets or establish which outfit first exercises this path.

## Follow the right bank

A nonzero body byte at `+0x30` sends `J12-19329` to the bank through manager `+0xA68`, row `+0x128 + 440 × actor index`. Zero selects the other bank at `+0x230 + 672 × actor index`. Keys four and five are word indices. A negative key selects an all-enabled mask for the tested bits. Otherwise the sex-specific first lookup supplies either a direct mask or a one-based row index with bit 15 set. Rows have stride 112 and the second key indexes a word in that row.

The low ten bits go to slot five, the next halfword's low seven to slot six. Bit 5 of the upper half controls a separate 12-bit selection. `J12-19278` can still ask for a color with the detail hidden. The test models valid rows and sentinel values. It does not prove safety for arbitrary indices.
