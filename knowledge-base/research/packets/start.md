# Read cursor positions in words

`J12-21246` queries the current pointer, byte position and byte capacity. It reconstructs the allocation base by subtracting used bytes from the current pointer. The consumer keeps that base at `+0xC04`. Convert the position and capacity to words before using `+0xC08` through `+0xC10`.

`J12-21259` initializes `0xDA8` bytes on this object. The first two pointers at `+4` and `+8` enclose eight-byte entries drawn from the device. The initialized command list starts with eleven four-word groups. Even an empty entry range can have the initial 44 words.

The probe uses six starting positions, including unaligned word counts, and three entry counts. A separate byte marker guards the end of the cache. The write hook checks every byte in the initialization span. The [command state checks](../optics/README.md) cover the lower query interface.

For a CPU-side capacity estimate, compute `base + 4 * (cursor + reserved)` and compare with the actual allocation end. A smaller count of written words does not reduce the allocation requirement. A successful CPU call cannot establish that a sealed list reached the screen.
