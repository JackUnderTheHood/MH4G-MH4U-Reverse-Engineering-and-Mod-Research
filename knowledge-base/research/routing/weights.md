# Which percentage is selected?

This consumer scales the accepted action. It cannot answer which action the monster will choose.

1. Read the child at active parameters `+0x70`. When the argument is zero, take its `+0x18` pointer. Otherwise take `+0x20`.
2. Rows have a signed halfword weight and a signed halfword percentage. A weight of minus one terminates the walk. The sum narrows to a signed halfword during accumulation.
3. For a positive total, use the unsigned action seed at state `+0x1D2` modulo the total. J12-04486 returns the quotient in R0 and the remainder in R1. This consumer uses R1.
4. Subtract one weight at a time. The first negative remainder selects the row. Multiply its percentage by the single-precision representation of 0.01. Missing inputs, an empty list and a nonpositive total leave S0 equal to one.

For synthetic rows (2,125) and (3,50), residues zero and one give 1.25. Residues two, three and four give 0.50. A zero-weight row does not win and a signed total of 32767 plus one falls back to one. This is deterministic for a given seed. A probability statement would also require the seed distribution and a model of the update path.

## Integration check

In the publication test, set bit 4 of `+0x7904` and supply either a nonzero `+0x53A` or bit 5 at `+0x7E80`. Groups two and four choose the second table. Group seven chooses the first. Group six is a negative control. Distinct synthetic tables and seven consecutive seeds distinguish the pointer choices at the final `+0x7908` store. Mode three retains the input seed. See [publication](publish.md) for the external services held constant.
