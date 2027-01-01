# Which records would a quest edit change?

Use [the placement index](../../formats/quest-placements.tsv) with both archive and quest number. It retains 508 members, including eight IDs repeated across the two numbered archives. The repeated copies match byte for byte within each stock title. Keep both keys. A replacement in one archive need not affect the other.

## Read one member safely

Start with the version and bounds checks in [the quest group reader](../../tools/quest_members.py). Its large directory is at member +0x28. The [placement reader](../../tools/placement_members.py) follows two more member-relative references.

| Source | Directory | Records |
| --- | --- | --- |
| +0x28 | Offsets to large groups, terminated by zero | Up to two ordinary entries per group in these files |
| +0x2C | Three small phase pointers then zero. Each leads to a zero-terminated list of cluster pointers. | Ordinary entries, often shared across phases |
| +0x30 | Four bytes at the referenced location precede the optional list | Invasion entries with four more bytes than an ordinary entry |

An ordinary quest actor row occupies 40 bytes. An invasion row occupies 44. A first word of all ones terminates each actor list. The selector is at zero. Room and position mode are at +9 and +10. Three floats start at +16. Three orientation words start at +28. The meaning of the extra invasion word remains open.

1. Validate every directory, offset, record size and terminator against the enclosing member. Do not advance into a neighboring list on a missing terminator.
2. Count references by archive, member, phase and row. Group edits by **member and record offset**. Keep equal coordinates at different offsets independent.
3. Compare the intended scope with every referring phase. Verify group counts and the row selector again after editing. An address alone should never be used across versions.
4. Read the [packet contract](packets.md) and check the position mode before expecting a direct coordinate copy. For a terrain change also check both floor queries and collision.

## Counts and their unit

| Measurement | Per region |
| --- | ---: |
| Distinct quest IDs | 500 |
| Large waves including empty ones | 549 |
| Large rows | 525 |
| Optional rows | 334 |
| Small references in phases zero, one and two | 9899 / 10001 / 10000 |
| Different small record locations within members | 10423 |
| Largest single small phase | 44 |

Exactly 485 small locations appear in one phase, 399 in two, and 9539 in three. The weighted sum is 29900. The 9938 shared locations must be considered when proposing a change limited to one phase. Each region has the same placement payloads in the measured order. Member offsets and unrelated localized content can differ.

PXF031 through PXF038 and the [totals](../../formats/placement-totals.json) cover three independent runs. Each numbered member goes through each phase with a fresh pool. The large selectors and optional rows are supplied directly. An optional row is tested as a first selection. Every one of the 30759 references per region reaches the actor consumer through a copied packet. A controlled service supplies the secondary parameter for two special option bytes. Event eligibility, live list turnover, chance, rendering and ground contact remain separate checks.
