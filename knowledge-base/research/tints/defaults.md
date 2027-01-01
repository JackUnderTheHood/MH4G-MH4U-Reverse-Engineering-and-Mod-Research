# Where the model defaults come from

Follow a type-five generator through its setup entry at table offset `+0x20`. The shared stage clears the previous color settings. The model stage then replaces the first two default words. Sampling the generator in the middle of that operation gives a convincing but temporary result.

| Model descriptor | Generator | Meaning at the end of setup |
| --- | --- | --- |
| `+0x18` low nibble | `+0x3C` bits 24 to 27 | Owner callback mode |
| `+0x18` bit 16 | `+0xE4` bit 10 | Select the overriding local mode |
| `+0x20` and `+0x24` | `+0x180` and `+0x184` | Copied floating pair |
| `+0x40` low byte | `+0x18C` low byte | Default color controls |
| `+0x48` and `+0x4C` | `+0x168` and `+0x16C` | Two packed defaults |
| Address of `+0x48` | `+0x178` | Source for the first default |

The selector and the [timed color distance](../particles/survey.md) are separate. The type code in descriptor byte one is also separate. `J12-18818` converts it to 14, 10, 6 or 9 for inputs one through four and eight otherwise.

## Independent controls

The [entry tests](../../tools/tints_probes.py) check the shared option against the separate clock flag. Either can turn on squaring of the auxiliary scalar. Four samples advance generator `+0x44`. The inputs have distinct starting values and a common nonzero slope so sample order is visible. The parent mirror and owner value suppression are tested separately.

The flag conversion in `J12-23234` combines owner options with both leading descriptor words and two later bytes. Its matrix has 512 cases per region. Check a single bit at a time in the second word and vary the first-word override independently. The fixture covers the normal path and one priority branch. Combined priorities beyond those inputs remain open.
