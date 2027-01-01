# SCST sound curves from bytes to the native response

Use the [sound curve checker](../../tools/sound_curves.py) with your own inputs. The first command needs only Python. The second adds SHA-256 checked titles, the three matching programs and the local ARM replay dependencies. It verifies the [saved coverage](../../formats/sound-curves.json).

```sh
python -B knowledge-base/tools/sound_curves.py
python -B knowledge-base/tools/sound_curves.py --titles TITLE_ROOT --config LOCAL_JSON
```

## File and loaded object

Read little-endian `SCST` version 17. The type is `rSoundCurveSet`, member type `0x0ECD7DF4`. The 16-byte header gives the version at 4, row count at 8 and curve count at 12. For each eight-byte row use signed halfwords at 2 and 4 for modes zero and one. A negative selector gives unity. Validate a nonnegative selector against the curve count before following it. A missing row also has a neutral path.

The following array holds 32-bit offsets from the **file base**. The [native reader](../file-types/audio.md) relocates them to pointers. The instance holds the two counts at `+0x64` and `+0x68`, rows at `+0x6C`, the first curve at `+0x70`, the pointer list at `+0x74` and the buffer at `+0x78`.

| Curve-relative location | Interpretation |
| --- | --- |
| `+0x00`, `+0x04` | Two unsigned 32-bit point counts |
| `+0x08` | Positive float extent |
| `+0x0C`, `+0x10` | Initial values for each direction half |
| `+0x14`, `+0x18` | Terminal values |
| `+0x1C` | Lower-half points followed by upper-half points. Each is a pair of floats |

For direction below 2048 use the first half. Otherwise use the second. At or above the extent return the terminal value. Below it, divide distance by extent and interpolate toward the first coordinate strictly greater than that fraction. Both selector functions branch into the same interpolation body. In the Japanese structural census it falls inside the range beginning at a movie factory. Use `CUF022` for this internal destination. Keep the original factory identity separate.

## Coverage and a counterexample

Japan has one effective member and each Western program has five. All eleven are byte-identical. The one distinct file has 319 rows. Of these, 141 have no ordinal, 16 more have no enabled selector, and 162 select both modes. The two selectors together reach all 314 curves. The 628 halves carry 1,939 point pairs. There are 31 coordinates at exactly one. Both halves of curve 282, counted from zero, repeat that terminal coordinate. A strict increase rule rejects valid data.

The comparison covers both sides of the direction split, missing rows, endpoints, interior keys and the float immediately before the extent for terminal keys. Native reads, relocated pointers, selector results and release are checked. The tolerance is 0.000002 in the response. Each program supplies 7,095 stock samples and 49 synthetic ones. The separate parser rejects 18 damaged controls. These checks establish the response calculation on the stated inputs. They do not predict the gain of a particular live sound.
