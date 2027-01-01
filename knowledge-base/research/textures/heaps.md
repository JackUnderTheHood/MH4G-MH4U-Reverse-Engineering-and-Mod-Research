# Follow a memory request through the two candidate pools

A pointer can describe three different events. Separate the descriptor allocation, selection of a payload pool and the actual payload request. Use `J12-12403` to identify a descriptor allocation. A successful return here does not reserve the texture bytes.

## Capacity

`J12-12334` starts at the list at `+0x54`. For each free node, take its start and length at `+0x10` and `+0x14`. Align the start, subtract the bytes lost to alignment and round the requested length up to four. Only a fitting span advances to the class checks.

- Class four compares the calculated end to a separate base plus 0x180000.
- Class six compares the high seven bits of the start and calculated end. The calculation uses the end itself, so an end exactly on a boundary matters.
- With neither condition, capacity can suffice on the tested list.

The direct checks use marker addresses and vary the initial alignment, size, start, class and request length. These addresses are synthetic. The free-list walk never allocates from them.

## Selection

For a request for one or two, test the requested pool first and the other pool second. With neither available, bit zero of the flags selects refusal with byte 255. Otherwise pool zero is the fallback. `J12-12299` returns the selection. `J12-12298` writes a placement byte and can also request the memory. The selector is different from the allocation result.

`J12-12297` goes to the chosen pool directly. Class one with flag two maps to six in the call to method `+0x28`. Check the requested alignment and class at that method before comparing buffers. `J12-12300` routes release to method `+0x38`.

The [CPU cases](../../tools/upload_probes.py) hold lock flags clear and intercept allocation and release. Real heap pressure, fragmentation and concurrency remain open.
