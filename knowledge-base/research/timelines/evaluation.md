# Evaluate one track

LANL version 5 carries the channel in byte one of the track. The high nibble of byte zero selects how to sample. The top halfword counts the keys. Read the loaded key address through the descriptor, then use the cached index on the link. Rewind and forward search both matter.

| Mode | Scalar path | Packed path |
| --- | --- | --- |
| 0 | Current key | Current word |
| 1 | Linear between the two values | Interpolate each byte using a weight in 256ths |
| 2 | Cubic Hermite with two side-specific tangents | Keep equal bytes, interpolate and clamp other lanes |
| 3 | Table-weighted transition | Quantize the table weight for four lanes |

Each key holds a float position, a value word, an incoming tangent and an outgoing tangent. At the midpoint of a cubic scalar segment, begin with half of each value. Add one eighth of the left outgoing tangent and subtract one eighth of the right incoming tangent. Keep the intermediate single-precision operations. Channel 13 steps, regardless of that nibble. Channels 14 through 18, 23 and 24 use the packed service between keys.

The last key delivers its value word directly. Even an exact lower endpoint can run floating-point arithmetic on the interpolated path. A negative zero can become positive zero. Compare the bytes **after** the operations. The search also has a backward completion path at the lower bound. For a full check compare the cursor, completion, modified object and pending byte together.
