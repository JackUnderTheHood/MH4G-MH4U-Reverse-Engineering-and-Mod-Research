# Decode the second program pass

Follow [the two command counts](overrides.md). The selector pass starts after the final float command. It reads integer tokens from the selected variables. The six repeating groups use 20 bytes each, beginning at long copy `12 + 20 × stage`. The table uses offsets within a group and decimal operations. For stage 0 through 5, add ten times the stage to each operation.

| Base operation | Offset | Bits | Conversion |
| ---: | --- | --- | --- |
| 1 | 8 | 0–3 | J12-12372 |
| 2 | 8 | 16–19 | J12-12372 |
| 3 | 0 | Three nibbles beginning at 0 | J12-12369 |
| 4 | 0 | Three nibbles beginning at 16 | J12-12369 |
| 5 | 4 | Three nibbles beginning at 0 | J12-12370 |
| 6 | 4 | Three three-bit fields at shifts 12, 16, 20 | J12-12373 |

For example, `0x8582` gives 12 in J12-12370 and 6 in J12-12373. Reusing a conversion because the input token is identical can change neighboring state. The [fixture](../../tools/combiner_probes.py) lists tested nonzero conversions and checks nearby input values. Zero is a valid result for several recognized inputs and also appears for unrecognized ones.

Four nonrepeating operations choose paired bits in the common word at long copy `+4`. Operations 20, 30, 40 and 50 replace bits 8 through 11 respectively and the corresponding bits 12 through 15. Each uses two inputs. J12-12376 sets the selected bit for `0x8578`. The tested alternative `0x8579` clears it. Other bits are preserved.

The first word also has two controls. Operation 60 clears bit 13 for `0x84C2` and sets it for the other tested tokens. Operation 61 maps `0x84C0` through `0x84C2` to zero through two at bits 8–9. The neighboring values keep the old bits. This is a separate case from the six groups.

## Reproduce and interpret

Run `python -B knowledge-base/tools/entry_checks.py --config <local-config>` with the three [local program images](../../../docs/rebuilding.md). The combiner family checks 938 direct helper calls per region. Those include eight flag cases, 384 float cases, 512 selector cases, ten boundary controls and 24 combined runs. Another 84 calls enter through J12-11713 and are kept separate from the direct count. The six small converters receive 272 direct tests in total per region.

The comparison models all operations from zero to 127 in each pass. It checks the exact bytes and preservation of other fields, the original arrays, updated pointers and cursor. It does not identify which descriptors a scene actually uses. Correlate the selected program and [record chain](../drawing/spans.md) before attributing any effect to a particular HUD or GP layer. See COF023–COF035 in the [register](findings.tsv).
