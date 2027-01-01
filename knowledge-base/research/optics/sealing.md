# From a command cache to the next pending job

A GP draw can change the final list length after the cache producer stops writing. Check the cached count and the job range in their own units. The native entry that writes an 80-word geometry group, J12-21249, also shares a historical range with an unrelated display setter. Use the exact callback listed in [display controls](../../regional/display-controls.tsv) for the latter.

## Follow J12-21252

| Step | Native consumer | Value to recheck |
| --- | --- | --- |
| 1 | J12-25485 | Difference between +0xC08 and +0xC0C in words, multiplied by four |
| 2 | J12-25492 | Cursor, exclusive end, job base and pending ordinal |
| 3 | J12-25495 | Four words at cache +0xC78 for offset, byte length, first job and count |
| 4 | J12-25481 | Property 0x206 gives the arena base |
| 5 | J12-21252 | Add an eight-byte record at +0xC38 and increment +0xC88 |

The final record contains the list address and its byte length. Its top two length bits carry the low two bits of the supplied kind. The first two counters can agree before the last bytes are written. The standalone span query can itself align a cursor by adding eight bytes when space remains. Do not use a previously observed displacement as the current absolute pointer.

The native tests compare 130 sealing calls per region and 48 standalone span cases. They vary the job index, existing flags, range kind and cache position. In the synthetic context the job table is at +0x18, the pending ordinal at +0x20 and the job stride is 28 bytes. A type-one record holds the list pointer at +4 and its length at +8.

## Replay the boundary

The [CPU harness](../../tools/seal_probes.py) stops at the real call to J12-25492 and checks the return address against J12-21252 +0x30. It supplies preselected pending blocks to the linked helper, transfers the resulting list and cursor back into the native model and resumes the original closer. The two synchronization services are controlled.

For each of six profiles, twelve insertions and twelve refusals with job flag 4 preserve the expected draw contents and job boundaries. The original closer adds 24 bytes to an eight-modulo-sixteen list and 32 to a sixteen-aligned one in the tested cases. On refusal it closes the untouched original. No installed hook, thread scheduling, screen swap or visible result is asserted.

With the three pinned native inputs and a directory of matching linked ELFs, run these from the repository root. The universal image is used with three separate native profiles.

~~~text
python -B knowledge-base/tools/ring_pose.py --config LOCAL.json --linked PRIVATE_ELFS
python -B knowledge-base/tools/ring_packets.py --linked PRIVATE_ELFS
python -B knowledge-base/tools/seal_probes.py --config LOCAL.json --linked PRIVATE_ELFS
~~~

There are 2,863 linked calls for the [packet controls](treatment.md) per profile. The 24 paired handoffs in this experiment are separate. Use the receipts in [the regional package table](../../regional/packages-128.tsv) to identify the programs.
