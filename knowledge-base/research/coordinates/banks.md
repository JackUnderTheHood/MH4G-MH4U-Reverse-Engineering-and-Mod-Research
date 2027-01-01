# Compare both sides of the particle

Use particle `+0xFC` and `+0xFE` for the two bank positions. Each bank occupies 32 bytes. The first two floats form pair zero. The next two form pair one. The following two are steps or input samples. A control word and common multiplier complete the bank.

1. Read bits 24 and 25 at particle `+0x0C`. Bit 24 selects the destination. Bit 25 selects the source.
2. Check the primary control word at particle `+0x10`. Bits 11 and 12 enable ordinary steps. Bits 29 and 30 select active time sources. A setup-only curve can leave an ordinary step.
3. For each ordinary axis, add the step to the source and write the destination. Multiply the stored step **after** this use.
4. With an active curve, evaluate using the selected clock and retained table sample. An absolute result can replace the destination directly. The additive route adds to the chosen source.
5. On paths that rebase, consider both values of the same axis after the write. When both exceed two, subtract two from each. When both fall below minus two, add two to each. Equality or a crossing in only one buffer leaves the pair alone.

The operation removes at most one period per update. Inputs of eight and eight become six and six. An enabled extra row uses its own step bits in the bank. Compare this CPU state separately from a texture choice, a submitted coordinate or the final image.
