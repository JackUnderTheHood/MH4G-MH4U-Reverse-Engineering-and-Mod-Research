# The auxiliary record and the two counters

Trace the model generator first. The pool has separate offsets for a scalar array and for particle side records. Use the low and high halfwords of `+0xD0` for their respective strides. Index with the low halfword of particle `+0x08`. Side record zero can live well beyond the first particle. Do not advance by the particle stride to find the next auxiliary value.

## Check draw order

- Generator `+0x44` advances for the controlled side path. The primary sample counter at `+0x48` can diverge immediately. Each table spans 4,096 entries. Only the index wraps in these short cases.
- A missing optional provider sets the low mode to two. With the optional record present it is one. Choose the byte at side `+0x11` by adding a remainder to the starting value. A nonzero result consumes an additional draw for `+0x1C`. The base value at `+0x14` still consumes a draw. Compare the resulting counter and both floating values.
- The halfword helper includes the upper step. A packed range with low half 6 and high half 3 can produce 6 through 9. The byte selector in `J12-05834` treats 3 as an exclusive count. With the same base it gives 6 through 8.
- In the ordinary admission control, the scalar starts at one and goes to the input block at `+0x20`. The extra product under generator bit 30 leaves the same numerical value in this case. A write count distinguishes the paths.

The [fixture](../../tools/particles_probes.py) also refuses the first admission service. Neither the wrapper nor the model entry gets to initialize the base then. A successful admission is a different question from the bit returned by the model initializer. Clearing particle bit 26 still permits two valid initial colors.
