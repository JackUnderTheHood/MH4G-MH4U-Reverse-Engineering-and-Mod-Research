# Stop a matching voice without losing the wrong link

Use `SQF011` to follow a stop request. The engine scans a pool at `+0x18` with stride 976. R1 selects the held request at voice `+0x290`. R2 and R3 select the cue and token at `+0x0C` and `+0x10`. A null request and all-ones IDs remove those individual filters. Activity at `+4` must still pass.

The first two stack words select a callback and context. The callback receives a pointer **to a slot** and the context. Dereference the slot once to get the voice. `SQF012–014` make the distinction testable. The sweep varies the three filters and two possible reasons to lock. Lock calls are recorded. The tests do not create concurrent workers.

## Three separate sweeps

- `SQF019` with zero sends matching voices to `SQF015`. With a nonzero argument it uses `SQF016`, which protects links matching either service word at `+0x88` and `+0x8C`.
- The same routine checks a different bank of 64 **active** entries at `+0x9D0`. In selective mode a zero route survives. Each released 16-byte row loses its link and key and gets token `-2`. The pending pass then releases occupied 36-byte entries regardless of that choice. At the end state 2 becomes 3 and the byte at `+0xDD0` clears.
- `SQF020` contacts two service endpoints, resets five tracks and clears both banks. The two trailing flag updates above are absent in the controlled comparison.

Both row resets preserve a byte beside the cleared region. Replay checks a nonzero marker at active `+3` and pending `+31`. Do not use a zero-filled row as the only oracle. A stop sent by the voice visitor and one sent by track cleanup go to [different command rings](../audio_publish/queues.md).
