# Which registration entries have a separate lifetime?

Follow the published manager from the [original ownership study](../renderer/hud-ownership.md). The measured clear is **8,192 bytes** starting at `+0x2C`. The old text treated `0x2000` as a decimal number. Markers immediately before and after the clear stay intact. The span accommodates 1,024 eight-byte pairs. This capacity does not establish an input validation check.

A null source clears the array pointer and count but leaves two intervening words unchanged. A supplied source contributes the pointer array and count at `+0x68` and `+0x6C`. The name pass prepares a different buffer before descriptor construction. Always resolve the pointer array again at teardown.

| Low six bits of kind | First slot word on startup | Second word | Request release for a nonzero first word |
| --- | --- | --- | --- |
| 0 | Cleared | Zero | No |
| 1 | Descriptor field `+0x20` | Zero | No |
| 2 | Cleared | Zero | Yes |
| 3 | Descriptor itself | Its index | No |
| 4 or 11 | New 104-byte material | Zero | Yes |
| 5 | New 56-byte state | Zero | Yes |
| 6 | New 48-byte state | Zero | Yes |
| 7 | New 116-byte state | Zero | Yes |
| 8 or 9 | Descriptor itself | Zero | No |
| 10 | New 60-byte group | Zero | Yes |
| 12 and 13 | Cleared | Zero | No |

Kind two is a useful counterexample. Startup writes an empty pair. Teardown still checks it when the probe supplies a later nonzero pointer. To attribute an acquisition in that slot, trace a later publisher.

The constructed cases use 16-byte alignment. Allocation failure keeps a null value and skips the initializer. A second test allows the native allocation wrapper and constructor to run together with only the external storage service replaced. See [state encodings](states.md) and [name groups](checks.md).

At teardown the external array and count survive the row release requests. The manager pointer is still published during the later retained-parent release, even though the count is already zero. The final tail restores the base tag. Do not judge readiness from that global alone.
