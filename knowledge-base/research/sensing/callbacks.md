# Two collision filters with different continuations

The paired tests run the same 288 combinations through J12-01312 and J12-01315. Locate the query via context `+0xD8`. A record must be active at `+5`. Reject a matching nonzero owner. Reject the specified record only when the query exclusion kind equals one. Both `record[0x10] & query[4]` and `record[0x14] & query[8]` must be nonzero.

## Pointer callback

The direct path also requires the payload at record `+0x54`. It writes the record at context `+0xE0` and clears `+0xE8`. A nonzero `+0xF4` replaces the incoming R1 with `+0xF8`. The external service receives the payload, original R0 and a context option among its arguments. A rejecting path preserves both sentinel words.

## Indexed dispatch

Use context `+0x110` to index the pointer list from manager `+0x88`. Forward the next word as R3 and the context and zero on the stack. A null payload can still reach this service. It can perform further checks, so entry into dispatch does not prove a collision.

The earlier Japanese findings `MF057` through `MF060` identify the two intersections. This extension adds owner, activity, exclusion, payload and forwarding controls across all three images.
