# Keyed transforms in ordinary effect lists

Start with the [ordinary EFL parser](../../tools/effect_lists.py). Its payload starts 48 bytes into the member. Follow the transform directory after the 16-byte rows and use the target as the origin of the [channel offsets](clocks.md). The [bounded checker](../../tools/transform_keys.py) reads the effective base and update members in each title. It keeps only [the regional counts](../../formats/transform-keys.json).

| Measured quantity | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Lists | 3,217 | 5,017 | 5,017 |
| Transform directory entries | 16,189 | 22,941 | 22,941 |
| With a nonzero channel distance | 59 | 131 | 131 |
| Scale | 41 | 109 | 109 |
| Translation | 10 | 14 | 14 |
| Rotation | 8 | 8 | 8 |
| Rows in those tracks | 207 | 439 | 439 |
| Linear tracks | 55 | 115 | 115 |
| Three-value tracks | 4 | 16 | 16 |
| Looping tracks | 2 | 10 | 10 |
| First time above zero | 15 | 15 | 15 |
| Integer time checks | 5,029 | 10,493 | 10,493 |

All 321 keyed entries have an incoming reference from a list row. Each has a single nonzero distance of 112 to its four-byte header. The other two distances are zero. The low byte gives the row count. Scale uses 2, 3, 4 or 7 rows, translation uses 2, 3 or 6 and rotation uses 3, 9, 11 or 12. Clock one and bit nine occur throughout. No independent function is assigned to that bit on a vector track. Each [28-byte key](vectors.md) has a strictly increasing unsigned time and three base-slope pairs. All measured slopes are zero. Loops start at zero and use mode one. These conditions constrain the checker. They do not define every valid file a game could accept.

## Repeat the CPU check

Use the local code configuration and the title directory described in the [environment notes](../../../docs/development-environment.md).

`python -B knowledge-base/tools/transform_keys.py --config LOCAL_CONFIG --titles LOCAL_TITLES`

The run checks every integer from zero through one beyond each last time. It compares interval class and vector against the independent formula, then feeds the descriptor through `J12-02992` with one corresponding channel enabled and a controlled owner. The second run checks the product and maximum, translation and rotation matrix. Vector tolerance is one millionth of the largest absolute input component, with a scale floor of one. The composed result uses four times that bound with a minimum tolerance of 0.00001. The maximum time observed is 130. These are CPU samples of the recorded inputs. They do not measure how often a particular effect appeared or which channel was enabled in a live scene.
