# Why a six-byte operation has several callers

Two [equipment preset helpers](../native/presets.md) also appear in other code. Keep the operation name generic. Establish what each buffer means at the caller.

- `J12-24665` clears a word and a halfword. Short monster records use that span before storing their fields. `J12-24661` clears ten bytes and `J12-24667` clears eight.
- `J12-24671` copies a word followed by a halfword. Three calls inside `J12-17430` implement a swap of adjacent six-byte values. The loop compares signed halfwords at row offset four. The three calls identify the copy entry independently of its equipment use.
- `J12-04497` is one instruction before `J12-04498`. It selects a zero pattern before entering the existing span filler. Calling the second entry directly with an arbitrary R2 would change the result.

The [tests](../../tools/signals_probes.py) use separate source and destination buffers, track unexpected writes and cover aligned lengths from zero to 148 including values around 32. They do not establish overlapping copy behavior. See [selector forms](selector.md) for the individual lengths.
