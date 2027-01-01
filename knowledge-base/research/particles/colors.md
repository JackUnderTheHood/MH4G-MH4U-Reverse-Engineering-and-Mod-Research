# The base color and the two output slots

A type-five particle keeps the packed base at `+0x104`. Do not infer that word from one endpoint at `+0xF0` or `+0xF4`. For a zero timed offset the source is the generator. Otherwise the initializer can compute the base from a [timed track](survey.md). It writes both output slots at birth. Later updates choose just one. A subsequent callback can change that choice of output again.

## Reconstruct one color

1. Read the unsigned halfword at model descriptor `+0x42`. Add a nonzero distance to the descriptor itself and resolve the [clock and color keys](../keyframes/colors.md).
2. For a timed source, look up the integer after incrementing the primary counter. Use its low byte as the pair weight. If the byte is zero, keep just bit eight of the integer. The words at table indices 448 and 703 give **zero and 256** respectively, despite identical low bytes. Preserve the weight in the high half of particle `+0x100`. The low byte has a [separate purpose](phase.md).
3. A negative header supplies an initial value but does not enable later base reads from the track. For a continuing track, particle `+0x10 & 0x20000` allows a write to `+0x104` in `J12-06300`. Test this bit directly. A changed endpoint alone cannot establish a new base.
4. At update time check particle `+0x0C & 0x40` and bits 12 to 15 of generator `+0x3C`. The odd modes from one to seven scale the top byte. The even modes from two to eight scale the other three. Multiply each chosen byte by the truncated product of 256 and the side gain, shift right eight, then keep the low byte. Large values can wrap. The tested zero and nine modes preserve the bytes.
5. Check the destination bit at 24. Only the selected endpoint receives this update. Then check the [scalar result](movement.md). A zero return here can leave the new endpoint in memory.

For the default branch, the first and second words are at generator `+0x168` and `+0x16C`. A nonzero low nibble of `+0x18C` mixes all four byte pairs. Bit four uses four different float draws. With bit four clear a single draw supplies all four weights. For each byte use `a + (((b - a) * weight) >> 8)` with an arithmetic shift. With no mix, bit five uses a single integer draw. Odd selects the first word. Without either option, the first word goes through directly.

The [bounded cases](../../tools/particles_probes.py) compare both counter movement and complete bytes across the three regions. They isolate the output before submission. The historical [ring diagnosis](../ring/materials.md) includes other owners and observations.
