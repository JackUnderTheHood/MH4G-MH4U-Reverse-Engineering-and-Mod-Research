# The 148-byte actor record

`J12-16014` prepares the long body. Measure offsets here from the first byte of the roster key. `SGF032` through `SGF052` give field widths and readers. Rerun the [tagged tests](../../tools/signals_probes.py) with the three unmodified programs to compare every byte under identical callback behavior.

## Part packing shared by both forms

For each of eight rows at monster state `+0x42E`, take the low four bits of the first count and the low twelve bits of the halfword two bytes into the row. Store the count in the high nibble of the output halfword. Advance six source bytes and two destination bytes. See [part definitions](../impacts/parts.md).

A second lane uses the next count and the halfword at row offset four. It requires a positive signed threshold at offset six of the corresponding ten-byte definition. Copy at most two qualifying rows in order. Unused output lanes remain zero. The tests include no qualifying rows, a match only in the last row and more than two matches.

## Two targets

After the part lanes come position, an additional component, placement height, two target triples and three narrowed angles. Compare the long body's `+0x2C` with the source positions from state `+0x218`. The source stride is 16. The outgoing stride is 12.

For type three with subtype two, resolve the byte index through the roster and require an active actor. A missing peer, an inactive peer or an index of 255 leaves the key at 65535. A valid peer supplies its own spawn key. Type eight combines the index with state `+0xB4E` as the high byte. The direct case widens the original index. The actor's own key remains at body offset zero.

## Local flag word

At `+0x60`, response modes one and two set different bits, 1 and 16 respectively. Values one, two and three at state `+0x51C` occupy bits 2 and 3. Positive timers set other bits. The [compact form](smaller.md) shares only part of this test. See `expect_full` for the complete independent expression and compare it before the virtual edits.

Current HP is at `+0x54`. Pending action group, ID and seed are split between `+0x5B`, `+0x51` and `+0x4A`. They need not describe the last action seen on screen. The test lets slot `+0x140` leave the flag word unchanged and slot `+0x138` leave the 20 bytes starting at `+0x7C` unchanged. A real override could populate that interval.
