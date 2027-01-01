# A second writer before particle creation

The model setup [copies two descriptor colors](../tints/defaults.md) and remembers the source at generator `+0x178`. An owner step can replace the generator values again, before the first [particle base store](../particles/colors.md).

| Step | What to compare |
| --- | --- |
| `J12-19158` | Clear a position delta in each compact transform. Even at zero transforms the linked generators can still receive their calls. |
| `J12-05930` | Copy time and the manager vector. If generator `+0x42` is below 51 and owner `+0xF0 & 0x100` is clear, copy the two range bytes. Invoke the owner service at table offset `+0xF4`. |
| `J12-22239` | Check the generator callback mode. Mode zero can rewrite the first default from its source. A nonzero low option nibble also updates the second word. Mode five has a palette path. Mode one leaves the tested defaults alone. |
| `J12-22240` | Optionally combine two colors. Unless a gate skips it, apply the [distance terms](fog.md). |
| `J12-06296` | Resolve the particle color from its own timed track or generator defaults. The base and two initial endpoints are separate stores. |

Mode zero can use a stored override or a manager palette when owner bit zero at `+0x228` is set. Bit one selects the palette. Mode five uses the palette independently of that bit. The index is at `+0x239`, one byte before the other [palette selector](../tints/callback.md). The manager can supply four different scale values. Inputs one and five select the same word and the same scale.

The optional product normalizes each byte by multiplying by the single-precision reciprocal of 255, multiplies the two normalized inputs and then scales by 255 and truncates. It includes the high byte. The subsequent multiply and add use RGB only. Compare a skipped product and a skipped final pass independently.
