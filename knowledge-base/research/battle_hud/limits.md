# Why an amount can stall, disappear or exceed one

The frame reads two positive HUD timers at `+0x1B4` and `+0x1B8` after its first panel calls. Each loses the current frame step, with a floor of zero, **only if its own Wystone cooldown is no longer positive**. The other slot may continue. Compare QF127 and QF128 with BHF026 and BHF027 before judging whether a shortened cooldown worked.

The final groups share a drawing mechanism. Their inputs differ.

| Group | Admission and amount | Control that distinguishes the path |
| --- | --- | --- |
| 0 | Class 7 and two nonzero work bytes. Divide `+0x33C` by `+0x33D`. | 12 divided by 8 writes 1.5. A zero numerator hides the group. |
| 1 | Class 0 and action 164 or 165. Exclude 255 at `+0x9DA`. Accept signed values through the selected maximum and divide by it. | Key 58 in any of four body positions changes 10 to 7. Eight can then fail. A signed value of minus one passes. |
| 3 | Positive signed `+0x29A` and nonpositive float `+0x29C`. Multiply by the single-precision representation of 0.01. | A value of 125 can exceed one. A positive delay keeps the destination unchanged. |

Every amount starts with a negative sentinel in the relevant controls. A hidden group can retain old data. Compare the [visibility bit and queue request](groups.md) on the same call. The invalid negative and overfull cases test the code path, without asserting that gameplay creates them. KDF003 uses the same two action codes for a different decision.
