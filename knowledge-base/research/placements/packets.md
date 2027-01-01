# From a selected quest row to an actor

This study connects the earlier [terrain observations](../maps/placements.md) with the [actor factory](../families/construction.md), [standing records](../exits/retirement.md) and [default coordinate path](coordinates.md). It starts with a supplied row. It does not choose a quest, determine the chance of an invasion or advance a scene.

## Two keys that are easy to confuse

J12-14053 uses **ten times the active wave plus the lane** as the large actor key. It finds the table position by counting earlier rows and adding the lane. For example, with one row in the first wave, lane zero of wave one has key ten and sits in slot one. The five descriptors start at quest manager +0xAC90. The associated parameter area starts at +0xACE0.

J12-14054 builds one small phase. A success enters a sixteen-byte descriptor at +0x8058 plus 2048 times the phase plus sixteen times the accepted row number. Count storage begins at +0x9858 with four bytes per phase. The key is 10000 plus 100 times the phase plus the accepted row number. The current phase is a signed byte at +0xAD0C. Validate it in the range zero to two.

J12-13834 chooses the large table below 10000. For the other keys it searches the **active** small list. A key left over from another phase can fail. The tests supply both sides of the 9999 to 10000 boundary. See PXF001 through PXF016 for registers, list admission and the free-record checks.

## What crosses the factory boundary?

| Offset | Descriptor in the quest manager | Packet on the caller stack |
| --- | --- | --- |
| +0 | Key, four bytes | First option, room, position mode and another option |
| +4 | Species halfword, a source byte and a gap | Further options. Do not compare byte six for the small packet. |
| +8 | Pointer to the selected member row | Three position floats |
| +12 | Small spawn record pointer, or a cleared word in the large control | Inside the position |
| +20 | Outside the sixteen-byte descriptor | Three orientation words |

The large path copies the 32 bytes beginning at source row +8. For selectors 13 through 16 it replaces packet byte zero with the low byte of the key plus 50. If the factory returns null, the descriptor returns to an empty key and cleared payload in the controlled calls.

The small path first reserves a record. It initializes a provisional key, then installs the phase key. Mode three starts in state one and mode four in state five. J12-13553 later rebuilds the packet from record fields and the member row resolved by the key. With the controlled actor result, it publishes at +0x4C and copies saved state back to the actor. Keep a free record available. The checks exercise free positions zero, one and 127. They establish no general recovery guarantee at capacity.

J12-15943 copies the room, position and orientation to state +0x14C, +0x198 and +0x1A8. The tests copy the observed packet into a second call to this consumer. The real factory, some auxiliary parameter choices and the post-registration maintenance pass are intercepted. This procedure tests byte continuity without claiming that an actor has appeared or moved.

## How to locate the two registrations

The [entry probes](../../tools/placement_probes.py) find a long shared portion of the small loop and a shorter species comparison on the large path. A caller cluster contains three large calls followed by a small call. Other checks follow the same regional member resolver, the matching quest test, the actor factory and the subindex setter.

After stack allocation the large packet starts at SP in the Japanese build and SP plus eight in the two Western builds. The active resource lives at +0xD480 or +0xDC88. The three subindex options start at +0xAD64 or +0xAD68. The large descriptor offset stays at +0xAC90. A single relocation would conflate these changes. The tests use a controlled quest-parameter branch and 600 synthetic entry calls per region before the separate [stock survey](lists.md).
