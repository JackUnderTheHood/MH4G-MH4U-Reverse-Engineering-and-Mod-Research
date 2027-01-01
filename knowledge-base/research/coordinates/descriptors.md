# Effective EFL model descriptors

The [file reader](../../tools/effect_lists.py) checks the ordinary directory, descriptors and dependency classes. The [coordinate check](../../tools/effect_coordinates.py) then follows the type five branch. Positions for both axis timelines refer to the model descriptor even when the axis switch sits inside another source block.

| Region | Model rows | Named animation | Primary coordinates | Dynamic subset | Controlled updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| JPN | 6,430 | 17 | 1,478 | 35 | 12,143 |
| USA | 8,950 | 65 | 2,010 | 67 | 16,407 |
| EUR | 8,950 | 65 | 2,010 | 67 | 16,407 |

No measured row uses both a named animation and the primary coordinate offset. Rows without either remain in the [totals](../../formats/effect-coordinates.json). One row can have a curve on each axis. Counts reflect resource occurrences. They include repeated files.

Start with a deterministic seed, initialize at zero and alternate buffers at unit steps. Check all 32 bytes after initialization and each update. Cover at least eight updates or continue to two beyond the last supplied time if longer. The native path and independent calculation agree on 44,957 updates. The looping cases require the [closing rule](polynomial.md).

The measured source has four pairs of base and range terms from byte zero through byte 31. The multiplier is at byte 32. At bytes 48 and 52, a nonzero word selects a timeline. The switches at bytes 56 and 60 choose addition for the corresponding axis. Validate the source and its target before reading.

This test can rule out a decoding or rebase error for these inputs. A cross-game brightness comparison also needs a matched active effect, texture, phase, material, draw order and final image.
