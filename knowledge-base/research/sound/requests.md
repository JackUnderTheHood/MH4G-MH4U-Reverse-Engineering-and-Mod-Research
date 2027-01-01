# Follow a sound request by ID

Start with the **owner**. An ID is local to one request table. A documented regular slash used a weapon-specific table at player `+0xDFC` with only 16 IDs. The common Charge Blade table at `+0xE08` admitted two additional candidates of interest, 72 and 82. See [the original comparison](../ring/audio.md) for the conditions. The current combined resource has a [separate request 257](opening.md).

## Read SREQ version 8

The member type is `2618DE3F`, suffix `srq`. The reader is J12-05447 (FTF558). Integers below are little-endian. Treat offsets as bytes. Require a 16-byte header with the signature at zero, version at 4, count at 8 and a word at 12 equal to `16 + 92 × count`. Bound that end by the member length.

| Row position | Interpretation |
| --- | --- |
| `+0x00` | The low halfword is the request ID. The next bytes are selector and velocity. |
| `+0x08` | A word selects the dispatch mode. Zero ends this path. One selects a bank. Two and three filter existing voices. |
| `+0x0C` to `+0x15` | Filter mode, three signed halfword tags at `+0x0E` and two priority controls at `+0x14`. |
| `+0x1C`, `+0x1E` | Signed next ID and group key. The terminator for the chain is minus one. |
| `+0x24`, `+0x28`, `+0x2C` | Two floating point inputs in decibels and a separate signed pitch term in cents. |
| `+0x54` | Slot in a directory of four-byte file offsets beginning at the end of the rows. All bits set skips that bank lookup. Follow the selected offset to a terminated name in this same member. |
| `+0x58` | The reader stores the resolved bank pointer here. Preserve the serialized word as opaque when inspecting a file. Thousands of these words are nonzero before loading. |

A parser must check both the slot bounds and the end of the referenced string. Do not serialize process pointers. The [bounded reader](../../tools/sound_members.py) returns only aggregate measurements from the three private title pairs.

## Distinguish ID from ordinal

J12-05446 (AUF002) builds a halfword map at the loaded object's `+0x84`. Its length is at `+0x88`. In the synthetic table `[72, 82, 55]` the length is 83 and ID 72 maps to ordinal zero. A lookup for 71 sees the missing marker `65535`. Map length is independent of the row count at `+0x68`. Row addresses are `rows + 92 × ordinal`.

J12-23452 (AUF003) can scan without the index. For duplicate IDs the scan finds the first occurrence while the builder overwrites the ordinal with the last occurrence. This difference was forced with synthetic rows. None of the measured request resources had duplicate or reserved IDs. The largest ID was 4,030 in each region. Check a proposed ordinal against the actual count even when the native fast path trusts it.

The alternate release path in J12-05445 can own a separate list. In the packed case it drops the bank references and frees the raw buffer. The lookup block has its own lifetime. Rebuild the map before using it with another buffer. A sound issue after an outfit change can also involve [model and sound ownership](../appearance/models.md). A plausible ID does not establish the right owner.

## Reproduce the counts

[The index replay](../../tools/sound_matrix.py) constructs a synthetic native directory from each table's IDs, compares every map slot, calls the actual lookup on every ID and rejects one out-of-range ID per table. It checked 2,617 tables and 61,767 rows for Japan, then 2,812 tables and 66,007 rows in each Western build. See [sound-selection.tsv](../../formats/sound-selection.tsv).

Follow [bank selection](banks.md) and [queue ownership](queue.md). Keep J12-23230 (AUF005) separate. That counted word accessor also has a caller in the equipment transform path. Its `+0x64` member alone cannot identify a sound bank.
