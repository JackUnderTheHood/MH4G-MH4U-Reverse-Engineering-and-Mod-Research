# Color inputs across the stock model lists

Read the type-five row in each effective ordinary [effect list](../../tools/effect_lists.py). Use the payload at member offset 48 as the origin of its descriptor distance. Inside the descriptor use a second origin for the timed color distance. The [regional ledger](../../formats/particle-colors.json) counts **rows**, so two references to the same descriptor still count twice.

| Quantity | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Model rows | 6,430 | 8,950 | 8,950 |
| Without timed color | 6,031 | 8,527 | 8,527 |
| Of those, unequal defaults | 193 | 337 | 337 |
| With timed color | 399 | 423 | 423 |
| With two distinct key sequences | 13 | 13 | 13 |
| Looping color tracks | 18 | 30 | 30 |
| First time above zero | 187 | 187 | 187 |
| Color keys | 1,185 | 1,273 | 1,273 |
| Integer update comparisons | 19,099 | 21,643 | 21,643 |

Each timed input has a four-byte header and 12 bytes per key. The key holds the time and two four-byte colors. Bit nine of the header coincides with identical color sequences in every measured track. A set bit avoids the pair mix. The two observed clock choices select different counters. The checker deliberately offsets the unused clock by one during updates. The surviving inputs have two to eighteen keys and a last time no greater than 300. These are observed bounds.

Run the [color channel comparison](../../tools/particle_colors.py) with the [private inputs](../../../docs/development-environment.md).

`python -B knowledge-base/tools/particle_colors.py --config LOCAL_CONFIG --titles LOCAL_TITLES`

The controlled initializer checks both endpoints, base, flags, retained weight and sample count. Each timed track then runs from time zero through one past the last key. Compare the base and the selected slot byte for byte. The test copies only the color input into a neutral model. It does not recreate the other emitters, camera, blending or screen result of any stock scene.
