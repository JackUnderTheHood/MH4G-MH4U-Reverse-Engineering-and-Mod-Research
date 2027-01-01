# Buffering, copies and return values

A resource stream can be ahead of the caller. To reproduce the offset after a read, use the logical position. A physical read log alone overstates how much of the file the caller consumed.

## Derive the helpers without a regional guess

The [helper probes](../../tools/resource_helpers.py) start from each region's own shader, chain and model paths. The shader path identifies the registrar, name update, heap selector, base initializer and base cleanup. The tiny chain path constructs a buffered reader, makes four reads and destroys it. Its reads call the same byte copier. The model reader shares this path and exposes the position and skip methods. The resulting wrapper's table gives the scalar readers. A forced skip across a buffer boundary identifies the refill. Only then are the addresses compared with [helpers.tsv](../../formats/helpers.tsv).

| Offset | Buffered reader field | Test |
| --- | --- | --- |
| +00 | Method table | Slot zero agrees with the closing routine |
| +04 | Underlying stream | Position, read and relative seek are separate operations |
| +08 | Allocated scratch | A 16-byte request uses 128-byte alignment |
| +0C | Next byte in scratch | Returns to zero on refill |
| +10 | Loaded byte count | A partial read can leave it below capacity |
| +14 | Requested capacity | Separate from amount currently loaded |

For the exercised calls the logical position is the underlying position minus loaded bytes plus cursor. Closing releases scratch and seeks by cursor minus loaded bytes relative to the underlying position. With 16 bytes cached and 13 used, refill keeps the last three and reads 13 more. The logical position remains 13. An empty stream returns zero from refill. The positive scalar tests always provide a full value.

## Registers and checks

The constructor takes wrapper, stream and capacity in R0–R2. The bulk reader takes wrapper, destination and count, returning the number supplied. The skip path advances a byte at a time with refills. The position method returns a byte position. The close method returns the wrapper. The stream test double provides position at +28, transfer at +34, length at +48 and seek at +4C. These offsets belong to the underlying stream's table.

| Wrapper table slot | Result on complete input |
| --- | --- |
| +08, +14 | Zero-extended and sign-extended 16-bit values in R0 |
| +0C, +18 | Four bytes returned in R0 |
| +10, +1C | Eight bytes returned in R0 and R1, low word first |
| +20, +24 | The tested floating point bit patterns in S0 and D0 |

The paired word and double-word readers return the same bits. That cannot establish the caller's signedness. A separate byte-copy test supplies destination, source and count in R0–R2. It exercises all 16 pairs of low address bits at 20 lengths, including zero and 1,025. Destination guards and the entire source are compared. Overlap and library ancestry remain open.

## What a stream result proves

In [streams.tsv](../../formats/streams.tsv), `fixture` is the unmodified synthetic case. A case such as `byte4` flips bit zero in that one byte. The script checks the reported return value, the number of allocations still held before deletion, and the cursor. An input method can reject a header while retaining scratch for its destructor. Some only buffer the bytes. Reaching a service does not prove the service can supply a game file.

A deliberately failed allocation is especially useful. The TEX and PTX probes both request 140 bytes with alignment 16. Neither installs a child at +D0 when the request returns null. TEX returns zero and PTX returns one. The two corrupted controls do not reach that allocation. Treat these as checkpoints on the CPU path. They say nothing about upload or pixels.

The synthetic XFS and movie tests supply no native file identity and stop before reading bytes. The probe for a grass settings object verifies the initial count of eight, including a changed byte after the count. For EMD see the separate optional tune lookup in [world resources](world.md). Counts of ARM entries in [runs.tsv](../../formats/runs.tsv) and [helper-runs.tsv](../../formats/helper-runs.tsv) include constructors and teardown. They are not counts of unique files.
