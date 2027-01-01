# Part attachment and the three-slot limit

Start with the count and bank at owner `+0x220` and `+0x224`. Each part occupies 168 bytes. The word at part `+0x94` has at least two consumers. The parent walk reads bits 8 through 15. The attachment matcher reads bits 24 through 31. See `APF062` and `BIF075`. A change meant for one field can corrupt the other if written as a full word.

`J12-16262` stores the owner at `+0x8D80`. A part can receive the address of the owner's header at `+0x8D30` through any of these independent matches.

| Member of selected definition | Selection |
| --- | --- |
| `+0x84` | Search 24-byte rows up to key minus one. Match the key and require an enable value of one at byte four. |
| `+0x94` | Compare the single full key. |
| `+0x98` | Follow the header's first pointer. Search 44-byte rows up to key minus one. |

The high byte on each of four synthetic parts is distinct. All eight combinations of list presence are tested with the first enable byte set to zero, one and two. The grouped match is intentionally in row four, beyond the three-slot state copy. One part stays unmatched. The actual attachment setter `J12-16576` runs. Read [model refresh](../apparel/README.md) for its owner checks.

## State copies

The grouped list can contain more than three rows. Only the first three enter the state bank at `+0x77EC`. Each destination uses 60 bytes. The first ten input bytes go to offsets 16 through 25. The last 32 go to offsets 28 through 59. The gap at 26 and 27 survives. Header fields go to `+0x78A0` and `+0x78A4`.

A refresh through `J12-16463` alone can leave old payloads inside inactive records. `J12-16304` clears the selected ranges before continuing at the refresh. The tests compare both entries with zero through four source rows. Inspect the active byte first.

The single descriptor has a separate copy at `+0x77B5`. A full key of `0x123` gives a stored byte of `0x23`. It would still fail a comparison with part selector `0x23`.

## Neighboring entry trap

`J12-16135` reaches the vector loader **28 bytes inside** the span assigned to `J12-16388`. Calling the latter at offset zero only ORs a mask into `+0x7E81` and returns. The loader takes a tag and four XYZ triples from the descriptor at definition `+0x90` and inserts a zero pad after each triple. It widens the byte at descriptor `+0x34` and copies two more words. A default descriptor exists. Its actual contents were not needed for the tagged inputs.
