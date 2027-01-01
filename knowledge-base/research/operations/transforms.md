# Movement and effect controls

The effect group, a member of the group and its owner use different flags. A single outer call can change several flags. Compare the bits below before attributing a visual result to interpolation.

| Control | Group +0xF0 bit 0x40000 | Secondary bit 0x4000 if +0x228 bit 2 is clear |
| --- | --- | --- |
| 0 | Clear | Set |
| 1 | Set | Clear |
| Other nonzero | Set | Set |

If the override bit is clear, set member +0x110 bit 7 when member +0x10C intersects 0x72. Otherwise the code requires bit 3 behind member +0x104 at offset 4 and at least one non-null group pointer at +0x30 or +0x1D0. With neither condition it clears that bit. The two direct calls into J12-19140 skip the preceding override write.

The orientation basis routine below has a separate mode switch. The no-store path for mode 1 is a useful control when comparing an attachment with its donor. Check the resulting transform before reasoning about emission, blending or the final image.

## OPF016 · Change the effect group override and refresh its members

J12-19139 at 0x00AE7C84. Nonzero r1 sets 0x40000. Zero clears it. The indexed span ends after a register self-copy. The next instruction at 0x00AE7C9C reads the member count. There is no return between these operations.

The flag is separate from the outer 0x4000 bit. Its effect on screen appearance cannot be isolated from the transform discrepancy by this evidence.

## OPF017 · Recompute bit 7 for each effect group member

J12-19140 at 0x00AE7C9C. The stride is 19 times 16 bytes. A set group bit 0x40000 forces the bit on all rows. Otherwise use member +0x10C mask 0x72, a flag behind +0x104 and the group pointers at +0x30 and +0x1D0. Two direct callers also enter here.

A stride of 0x130 here has no relationship to the quest row. The downstream visual or timing effect of this member bit is open.

## OPF018 · Update group override and the conditional secondary flag

J12-22244 at 0x00C2CF0C. The call at 0x00C2CF18 runs OPF016 first. If +0x228 bit 2 is clear, r1 equal to one clears 0x4000. Other values set it. Both exits restore the caller at 0x00C2CF3C.

Nonzero and equal to one are distinct tests. Work beginning at 0x00C2CF40 follows a return and is excluded from this role.

## OPF019 · Rebuild three basis rows for selected orientation modes

J12-18821 at 0x00AC4684. Subtract two and use an unsigned seven-way dispatch. Modes 2 and 6, 3 and 7, 4 and 8 share three axis choices. Mode 5 and out-of-range values return. Cross products and guarded normalizations feed three rows at stride 0x10. Their fourth components are zero.

This explains why mode 1 has no row stores. It cannot identify a final effect attachment, drawing order or brightness cause.

## OPF020 · Compare a contact scalar with a limit and prepare optional outputs

J12-01952 at 0x001EFBF8. After the helper and local copy, compare the prepared scalar with r1 +0xC. For ordered finite inputs, return one when the scalar is at most the limit. The difference reaches 0x00BC419C for each non-null destination. The second path also negates vector components and subtracts the scaled vector from three input components.

The space and geometric interpretation remain open. A return of one is not a damage value, a hit identifier or proof of a final position.
