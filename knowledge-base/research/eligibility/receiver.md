# Follow one contact into the receiving object

At `J12-21204`, R0 is the manager, R1 points at the event and R2 points at the receiver. The two sides have different meanings for offset `+0x34`. The event supplies its serial. The receiver holds an accumulating halfword.

The nine [pair routines](../contacts/geometry.md) also feed another path with a body resolver. Here the probe takes the exact 12 position bytes from a direct call and compares them with the three receiver words. It checks later shapes on either side, the last valid entries of the two banks and the first invalid positions.

With radius one and parallel test axes, separation two does not produce the same result for every type. Pairs (2,1) and (2,2) miss at tangency. For (3,3), only 0.5 and 1 hit among the eight tested separations, including a miss at zero. These are controls for this arrangement. They do not define a universal contact rule.

On the first hit:

- Set the receiver byte at `+0x06` to one. Store the point at `+0x20` and append the serial to the 20 halfwords starting at `+0x42`. A cursor of 19 wraps after the write. Values of 20 or more restart at slot zero before the write.
- Normally add event `+0x38`. With either bit of receiver mask `0x30` at `+0x08`, select a byte using event bits 18 through 20 at `+0x40`. Set the event return bit, copy back the coordinates and widen the class byte. The accumulator can wrap at 65536.
- A separate bit `0x2000` in the receiver description requests a pair of services. It also returns coordinates and clears event byte six. Two predicate values govern a third possible call. The services are observed at their boundaries.

A contribution to this accumulator does not establish an HP change. See the [impact study](../impacts/README.md) for other damage channels. No audio or graphics device is involved in this replay.
