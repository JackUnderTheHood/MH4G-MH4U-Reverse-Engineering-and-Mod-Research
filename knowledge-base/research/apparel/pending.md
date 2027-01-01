# Pending equipment and the model change mask

Read the current avatar through the actor at `+0xE30`. The input record is mutable. Start a test with different values in the active record, the pending record and the box.

1. `J12-19318` converts the armor kind to slot `i`. It normalizes the ID, copies 28 bytes to `+0x118 + 28 × i` and sets bit `i` of `+0x230`.
2. Kind six stops here. For the first five slots, `J12-04260` reads the definition for the selected sex. A zero model on kinds 1, 2 or 4 selects a fallback. A variant outside 0–5 uses the first fallback.
3. Compare the result to `+0x1F8 + 4 × i`. On a mismatch, write `+0x214 + 4 × i` and set bit `i` of `+0x232`. On equality clear that bit. The old pending word stays in memory.

A useful negative control is an equal model with a different dye. The record becomes dirty while the model bit clears. A stale model word alone cannot tell a preview or outfit tool that a model change is pending.

`J12-19322` writes the normalized weapon to `+0x1DC` and a mode at `+0x234`. Nonzero `r2` selects 1, zero selects 2. The active weapon at `+0x1C0` is a different record. APF007–009 cover 96 armor updates, 112 weapon updates and 336 resolver calls per build. The tests end before resource loading and visible replacement.
