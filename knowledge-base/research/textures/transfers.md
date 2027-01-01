# Distinguish a mapped pointer from an enqueued transfer

`J12-12392` takes a texture in R0. In the controls, placements zero and three return the current base. One and two create a 48-byte transfer object. An upload can require multiple spans even when the caller sees just one pointer.

| Requested bytes with test maximum 1024 | Destination seen by the writer | Transfer data |
| ---: | --- | --- |
| 512 | First staging allocation | 512 bytes |
| 1024 | First staging allocation | 1024 bytes |
| 1032 | Separate linear scratch | 1024 and 8 bytes |
| 3064 | Separate linear scratch | 1024, 1024 and 1016 bytes |

The maximum is an input to the test. Inspect the actual configuration before applying the split. Each external record holds the destination, staging allocation and byte count. A single record fits inline at transfer `+0x1C`.

## Close a write

`J12-12395` takes consecutive bytes from the mapping and populates the spans. It hands the transfer to `J12-21248`. A queue entry at the array behind device `+0x8A80` owns a reference. The submitter can now drop its own reference and free temporary linear storage. Check the count at `+0x8A84` and the actual queued pointer before treating a cleared mapping as a failure. No device completion occurs in these tests.

A related path, `J12-20715`, reads the installed child at `+0xD0`. A placement-zero object can be moved into a suitable pool, with the previous base kept or released according to R2. Existing placements one and two take a short path. Three is refused. This entry reaches an internal block 144 bytes into the interval labeled `J12-12382`. Calling the **start** of that interval instead gives the bit-width selector.

The [file reader](files.md) has its own entry. A successful file read, queue retention, device completion and visible output each need their own evidence.
