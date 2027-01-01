# How the motion pass changes the two positions

`J12-21145` inverts **both** bank bits at particle `+0x0C`. It reads the new source from `+0x20` or `+0x30`, copies the first three singles into the new destination and clears the fourth lane. It replaces the low half of the options and advances the time at `+0x14`. The controls include equal selectors and a time that wraps to zero.

For default motion follow the side row using the upper stride half at generator `+0xD0`. With no separate attachment, multiply its local point by the parent axis scales and apply the parent transform. The [test](../../tools/tints_probes.py) uses scales (2, 3, 4) and translation (1, 3, 5). The local point (−5, 2, 3) therefore becomes (−9, 9, 17). `J12-21146` writes this new position into **both** banks.

Check the side mode before following the optional addition. If a step would go below zero, the service returns one before writing the sum. The caller can translate that to removal. A sum exactly at the upper bound retains the option. A larger sum clamps and clears it. The delay byte counts down only after the negative check. A substituted service records the zero-delay handoff.

These controls do not establish the attachment-specific path or a projected location on screen.
