# Every effective LMT motion descriptor

The [reader](../../tools/motion_curves.py) uses the effective base and update archives and the version 67 bounds in the [format catalog](../../formats/README.md). Count every occurrence, including repeated assets. Inspect each key width and duration. Independently decode one value per descriptor.

| Region | Clips | Tracks | Keys |
| --- | ---: | ---: | ---: |
| JPN | 20,416 | 713,360 | 39,975,186 |
| USA | 23,412 | 732,404 | 40,672,238 |
| EUR | 23,412 | 732,404 | 40,672,238 |

A track with a key stream has exactly one terminal zero duration and no earlier zero. Adding the durations gives the clip position count minus one. Constant tracks use the inline block. The longest measured stream has 2,118 keys.

## What the CPU comparison covers

The probe checks the initializer for every descriptor. For a variable track, select the slot number plus the ordinal of the descriptor, reduced modulo the key count. Supply its correct cumulative start and current pointer. Sample the midpoint if the key has a successor, or the terminal value otherwise. This deterministic spread does not replay every possible seek. The [separate cursor tests](cursors.md) exercise forward and backward seeks.

Inline values and cursor writes must agree exactly. An evaluated component must be within four millionths times the greater of one and its expected magnitude. The [aggregate](../../formats/motion-curves.json) separates codecs, destination channels, midpoints and terminal positions. These results cover the supplied tracks. A particular live action, camera, contact window or final model pose needs separate evidence.
