# Check the draw state that survives a screen pass

J12-11677 saves state and J12-11671 restores it. The depth at +0x66E8 selects a slot at `+0x1210 + depth * 0x10F0`. Compare the same context before saving and after a matching restore. Do not pop an empty stack.

| Mode | Bytes and contents checked |
| --- | --- |
| Full | 240 bytes starting at +0x120, followed by four bytes per extension entry |
| Compact | First 208 bytes, followed by selected values from the table at +0x210 |

Compact mode uses indices 128, 132, 131, 134, 135, 257, 0 and 1 in that order. These values occupy the tail of the 240-byte snapshot. The restore also writes them to their selected slots. No complete extension-table restore follows from this test. The [probe](../../tools/quad_probes.py) uses starting depths zero through four and extension counts 0, 1, 35 and 1,024 within allocated guest memory.

## Rebuild a rectangle and its vertices

J12-11679 compares four words at +0x12C and marks +0x128 bit three when any differ. Changing the fifth supplied word does nothing. J12-11678 independently selects a stage and up to two resources. With the tested enable present, stages four and five use option 64 and ten uses 32. A repeated identical request avoids rebinding.

J12-11708 advances the next vertex address at +0x1C by count times stride. It also returns the previous pointer and appends a draw record with the starting vertex and count. Modes 16 and 64 block the tested allocation. J12-24500 can change state even when it gets no vertex space. Check both the key count and actual written span.

For a rectangle `(x, y, r, b)` on a surface of dimensions `(w, h)`, a successful J12-24500 produces four 16-byte vertices.

| Clip X | Clip Y | U | V |
| ---: | ---: | --- | --- |
| −1 | 1 | x / w | b / h |
| −1 | −1 | x / w | y / h |
| 1 | 1 | r / w | b / h |
| 1 | −1 | r / w | y / h |

The test includes negative and oversized coordinates. The writer preserves the ratios. A sampler can still apply its own rules later. The [scene filter](gradient.md) uses a different 12-byte vertex layout.
