# Read an aligned draw matrix without confusing the pointer and its target

Start with the word at draw context +0x420. In the tested builds, J12-11668 clears its bottom four bits. J12-11667 does the same and adds 0x80. These are addresses into a [camera matrix group](../projections/constants.md). The meaning of the four discarded bits remains open.

J12-12247 supplies the same context to both readers. It copies the first 64 bytes of the group to request +0xD8 and the third matrix to +0x118. The 64 bytes in between are skipped. A separate four-word vector comes from the context at +0x12C and goes to request +0x158. The probe uses three distinguishable matrices, every low-nibble value and a return marker from the intercepted submitter.

## Why this matters for GP sorting

Inside J12-12248 at +0x6C4, the view reader supplies the aligned base. The following path takes floats at +0x08, +0x18, +0x28 and +0x38 from that base and combines them with position values. Another call appears in J12-12250 at +0x980. The [historical comparison](../ring/materials.md) also identifies a separate signed bias, a converted depth and a key write. Keep the rendering context, draw context, matrix address and per-object model separate when recording an observation.

See [the local sort replay](sort.md) for the paths after the pointer read, including an alternative without a bias read.

The direct tests in WCF041–043 establish the pointer and copy contract. J12-12248 and J12-12250 are wider intervals. This path alone cannot label all of either function. It also cannot determine a live matrix, final sort order, pixel brightness or a cause for the remaining GP difference.
