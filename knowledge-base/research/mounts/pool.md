# Calculate one model generator's reservation

The [class switch](../generators/classes.md) selects the type 5 constructor. Its +0x18 method J12-06297 first performs ordinary admission. The following arithmetic applies to an admitted row with bounded values.

1. Start with 288 bytes. When the halfword at type descriptor +0x134 is zero, no coordinate state is added. Otherwise add 32 bytes and a further 32 times bits 24 through 27 of the word at +0x138. The earlier 32-byte finding covers a zero nibble.
2. J12-05875 rounds the base and the additional length separately to multiples of sixteen. The halfword at generator +0xCC receives the aligned base. The halfword at +0xCE receives the combined stride. Guard for overflow before calling. A zero low half of the aligned base returns failure.
3. Multiply the stride by the [effective capacity](storage.md). Add the width from J12-05837 times capacity. Then add the width from J12-23465 times capacity rounded **as one bank** to sixteen bytes.
4. If J12-02472 accepts the kind and the type descriptor's first word contains both masks 0x800000 and 0x40000, add another 48 bytes per slot. The accepted kinds here and the generator constructor switch differ.
5. The resulting length at generator +0x1C contributes to the [member allocation](../generators/transforms.md). Generator +0x20 points into the reservation once the assignment method runs.

For the [shipped GP list](release.md), all five capacities are one in the controlled mount. The strides are 288, 320, 320, 320 and 320. The reservations are 400, 432, 432, 432 and 400. The last generator has a smaller auxiliary width. This distinguishes a slot stride from the full reservation.

The independent reservation tests include nonaligned inputs, all nibble values, zero capacity, extra flags and halfword wrap controls. They exercise setup. Active particle counts, material color and actual draw cost need separate measurements.
