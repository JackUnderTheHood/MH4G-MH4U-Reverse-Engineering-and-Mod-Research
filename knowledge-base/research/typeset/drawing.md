# From a paired group to a text record

The paired path at `J12-18933` receives a controller, drawing context, span state and text descriptor. The partner supplies a header and a first child. After the initial flush, a missing child prevents the group walk. Otherwise the effective count in the tests is the smaller of the list length and the logical count times the number of copies including the original.

1. `J12-18972` selects a 64-byte group by shifting the header word at `+0x24` right once. Bit zero enables the basis. Bits 28 through 31 of the span control being three cause the tested draw-origin addition.
2. `J12-18971` uses a key table indexed by the upper three control bits. Selectors zero through four give slots 391, 391, 392, 393 and 394. A zero pointer result uses the fallback array. When the stored pointer differs only in its low four tag bits, the test sees no write.
3. The walk calls the [leaf record writer](../drawing/records.md) with a pointer **sixteen bytes into** the selected leaf. It increments the span count and a halfword in the controller.
4. A change in page or ordinal can cause a [span boundary](../drawing/spans.md). The number of calls alone cannot tell how many distinct output records survived.

The tests separate control-flow counts from full CPU record assembly. The 64-byte group has its own array. An 80-byte text record is unrelated to the group stride.
