# From an archive entry to the right native method

An archive member has a numeric type. Its name can be misleading. Use the type, its registered class, the file signature and the actual reader together. The [dispatch table](../../formats/dispatch.tsv) lists the observed chain for each build. Addresses are runtime program addresses. Descriptor and method table addresses are data.

## Find the class

1. Overlay the update on the base by exact title path. Count a replaced file once. Keep separate counts for separate members, even when they hold the same data. The [inventory](../../formats/catalog.tsv) uses a leading dot for a standalone file and an eight-digit type key for an ARC member.
2. For a member, try the low 31 bits of the complemented standard CRC-32 of a case-sensitive ASCII class label, without the final zero. For example, the Python expression is `(~zlib.crc32(b"rTexture")) & 0x7FFFFFFF`. Check for ambiguous hits. A hash hit alone does not establish a type.
3. Follow the local reference to the label, then its call to the type registrar. Run the initializer on fresh synthetic globals. Capture the arguments, the return to the caller and the resulting descriptor. Check the stored class label, parent, size and key. A single initializer can register more than one type.
4. Follow the descriptor's method table to its factory. Run it both with failed allocation and with guarded synthetic storage. On success check the actual instance table and call the type and suffix getters. These should agree with the descriptor. A suffix can still name multiple types.
5. Use that instance's methods. Confirm that the reader reaches its first stream operation or, for the empty base class, returns without input. For more evidence use the [complete synthetic calls](../../formats/streams.tsv). A class can be registered even when no matching game file was seen.

The survey recovered 43 member keys per build. Another four classes match standalone suffixes. A class with both kinds of evidence is counted in the member group. There are 89 class rows for Japan and 93 each for the US and Europe. A scan limited to local references and the tested initialization shape can miss additional classes. These figures describe recoveries, not the size of the engine's class system.

The four extra Western registrations are `rGUI`, `rGUIMessage`, `rGUIFont` and `rGUIIconInfo`. Their factories and synthetic readers work independently in each Western program. None of their keys occurred in the surveyed archives. The Western programs also load the layout family used in Japan. See [messages and fonts](text.md).

## What the pointers mean

All offsets in this section are hexadecimal. At the registrar, R0 is the writable descriptor, R1 the class label, R2 the parent descriptor and R3 the requested object size. The name update consumes bytes until zero and takes its initial state in R1. The registrar can also take an explicit key. The hash test covers the computed path.

| Base | Offset | Observation |
| --- | --- | --- |
| Descriptor | +00, +04, +10 | Descriptor table, name, parent |
| Descriptor | +18 | Bits 0–22 hold size. Bits 23–28 select a pool. Preserve the upper bits. |
| Descriptor | +1C | Type key |
| Descriptor table | +08 | Factory, called with the descriptor in R0 |
| Resource | +00, +04 | Instance table and initial 16-bit marker 0x5253 before derived setup |
| Resource | +48, +4C, +50 | Base initialization writes 1, 0 and 0x200. No universal live flag interpretation follows. |
| Resource | +60 | Initial word 0xFFFFFFFF |
| Instance table | +04 | Deleting cleanup on the synthetic heap |
| Instance table | +14, +1C | Type and suffix getters |
| Instance table | +2C | Reader with the instance in R0 and stream in R1 |
| Instance table | +3C | Optional separate reset method |

Do not confuse the descriptor table with the instance table. A newly initialized base clears the first byte at +08. The patterned control shows that the following 63 bytes need not be clear. The base cleanup resets the table and clears two halfwords. The deleting wrapper also releases the allocation. A factory that returns null for both direct calls to a base type supplies no tested instance. Here `rLtSoundSource` and `rConstraint` simply returned null. The `rMovie` base yielded an empty suffix and a reader that returned zero.

## How far a reset goes

[Release probes](../../formats/release.tsv) exercise every nonzero +3C dispatch in this census. The offsets are deliberately seeded test sites, not a complete ownership map. Each test keeps the instance table, checks the guards and finishes with one deletion. For graphics objects a two-reference child loses one reference. For two geometry cases a child method receives the dummy object. The Western GUI cases start with a successfully read synthetic stream.

One important exception is `rEnemyDtBasePos`. With count 1 at +88, the reset frees the four supplied buffers and clears that count. The four words at +64, +70, +74 and +78 still contain the same pointer bits. Treat those words as expired. The deleting cleanup in that state did not release them again. This observation says nothing about other owners or arbitrary repeated resets.

## Regional checks

The three recoveries start from their own type keys and class references. No address delta, existing match grade or nearest function is an input. The [method index](../../formats/roles.tsv) joins a method to its finding. Find the exact methods first, then consult the historical JPN ranges. An entry inside a historical range does not name its owner. Multiple classes can share an initializer, reader or getter. See the [common helpers](streams.md) for the separate argument and boundary tests.
