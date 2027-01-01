# Which status slots contribute to the mask

After checking local eligibility, WPF008 at JPN `0x00B0C234` builds one 32-bit word at work `+0x800`. A failed check preserves the old word. The [reset](reset.md) clears the inputs before it calls this builder.

| Index into the 29 floats at `+0x824` | Base bit when positive | Additional condition |
| --- | --- | --- |
| 0 to 4 | index | None |
| 5 and 6 | None | No contribution |
| 7 to 25 | index minus 2 | Index 15, 22 or 23 can set a second bit |
| 26 | None | No contribution |
| 27 and 28 | index minus 3 | None |

At indices 15, 22 and 23, a type byte of 2 at `+0x804 + index` adds bit 28, 26 or 27 respectively, only when the corresponding timer is positive. For example, index 22 with a positive time and type 2 contributes `0x04100000`. A zero timer contributes nothing. Do not substitute the active Wystone bits 20 and 21 in the word at `+0x1F8`.

The 261 one-hot cases vary index, timer sign and type. Two further cases check preservation when the actor gate fails. A second float bank begins at `+0x898` and a second byte bank at `+0x90C`. The reset visits all 29 positions in each bank. The bit test here does not establish an ailment name or the duration units for any position.
