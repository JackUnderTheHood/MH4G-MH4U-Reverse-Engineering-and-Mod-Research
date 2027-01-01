# Root reset, turn words and yaw repair

`J12-19254` initializes the root, separate offset and cached displacement from a common input. It resets the timing block and earlier-motion marker, calls the layer-count routine and ends by associating the actor with a helper at `+0xD90`. The helper can recognize a type through its parent chain. A null owner clears the pointer but retains the old tag. Recheck the pointer first.

`J12-19253` performs a narrower reset. It copies the default triple to the root and actor position and clears the three direction words. It then enters `J12-19213`, which scales each unsigned word by `2π / 65536`. The actor method at `+0x80` can add π to the third angle. The helper itself accepts full words. The movement tick masks them to 16 bits before calling it.

The rotated displacement uses the Z, X and Y turns in sequence. Each turn is stored in its own word, starting at actor `+0xD20` in X, Y, Z order. The independent controls set one nonzero axis at a time.

## Why a small yaw change can disappear

After the layer update, a set low bit in actor `+0xD64`, rotation order four and a change in the quaternion component at `+0x54` admit the correction. The [Euler getter](../optics/rotation.md) is sensitive to order and poles. The tick scales Y into turn units, **adds 0.5 and truncates toward zero**, then takes the low halfword. The fixture recovers −8191 for an input equivalent to −8192. This is not symmetric rounding.

A signed wrapped difference from −2 through 2 leaves the stored yaw alone. Beyond that band the tick replaces `+0xD24`, calls the orientation routine again and sets `+0xD44`. The tests include both sides of zero, positive and negative 45-degree inputs and a disabled order. The comparison is about the actor state only.
