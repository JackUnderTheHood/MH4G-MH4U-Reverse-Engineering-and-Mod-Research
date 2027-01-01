# Retained inputs and derived binding data

The kind-four and kind-eleven paths share `J12-12309`. The 104-byte object starts with a reference header and retains the 40 supplied material bytes at `+0x10`. The later values are computed on the CPU.

| Position | Check |
| --- | --- |
| `+0x38` | Probe all 256 low-byte values with other fields zero. The mapping of 0 through 8 repeats from 9 through 17. Values 7 and 8 select the same pair. From 18 the pair stays zero. |
| `+0x3C` | The two independent addressing choices start at bits 8 and 11 of the first input word. |
| `+0x58` | Inputs 1, 0.25, 0.75 and 0.5 become channel bytes 255, 63, 191 and 127 in order. |
| `+0x60` | For the tested finite values the low 13 bits encode a signed quantity scaled by 256. At 16 the result saturates at 4095. |
| `+0x64` | The first bit comes from a flag. The tested fraction occupies bits 1 through 23. At `+0x67` the adjusted exponent of an independent float replaces the high byte. |

An address-like number in these positions can be a flag or a numeric encoding. Check the relevant input and vary it before following a presumed pointer.

Kinds five and six have shorter bindings. The former retains four words and exposes two trailing masks. The latter retains two words and expands the isolated three low bits. Kind seven stores two 32-byte blocks following a 52-byte prefix. With the selected inputs its first block includes two half-precision values. At 0.5, read minus 0.5 then plus 0.5.

These controls describe selected fields of the native constructors. Actual shader inputs, texture sampling and visible output need separate evidence.
