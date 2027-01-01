# Count bytes before reading a texture pointer

The 140-byte texture object, its child view, the file directory and the memory behind an encoded address are different things. Start at the source format byte at `+0x24`. The graphics word at `+0x60` belongs to a different table.

## Work one level at a time

Shift each dimension right by the level and keep at least one pixel. The level routine `J12-12384` takes the result address, width, height and level in R0 through R3. Pass the source code on the stack.

| Source code | Row bytes | Rows |
| --- | --- | --- |
| 11 | Round width up to a multiple of four, divide by four and multiply by eight | Height divided by four, rounded up |
| 12 | The same block count times sixteen | The same block height |
| Other measured codes | Multiply by the bit width, drop fractional bytes and round up to a four-byte boundary | Pixel height |

The exact bit widths are in [the pitch controls](../../tools/textures_probes.py). Four-bit inputs only one pixel wide can yield a zero pitch. The survey rejects an empty span. Use the separate [stock file test](files.md) to learn which shapes actually occur.

For code 11 at 64 by 64, the first four levels use 2048, 512, 128 and 32 bytes. The four-level extent is 2720. This reproduces the earlier [queue sizing case](../performance/queue.md). An array with three such layers needs three complete extents. To obtain the last level of the last layer add two extents and the sum of the first three levels. The local result has a pointer and two row lengths.

## Storage and ownership

`J12-12396` first works out the height and byte span. For the primary display case see [actual height](surfaces.md). A proposed donor must have the same high type and enough space after rounding the requested offset up to a multiple of 128 bytes. For an 8192-byte image with a one-byte offset, a donor of 8319 fails and 8320 succeeds. Changing to the wrong type fails even with spare space.

The descriptor records a retained donor at `+0x30`. The address used for encoding is translated before conversion to eight-byte units at `+0x64`. For a cube, the other five addresses follow it. They use one sixth of the total bytes divided by eight as the step, with masked high bits. The tests use an identity translator. They establish CPU arithmetic and lifetime, with no measurement of device address translation or sampling.
