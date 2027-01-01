# Two more formatting paths near the weapon control

J12-20261 prepares **two unsigned replacements**. After converting both buffers it calls the replacement service for slots 0 and 1, then requests bank 3. A base 10 value of 2 followed by 3 distinguishes the templates.

| Key | First | Second |
| ---: | --- | --- |
| 118 | `02` | `03` |
| 119 | `002` | `003` |
| 155 | `2` | `03` |
| 151 and tested defaults | `2` | `3` |

Padding sets a minimum width. Larger values in the test keep their extra digits. J12-20211 chooses one of two handle pairs using its third argument. A missing word stops the route. When both are present, it forwards the values with key 151. J12-20212 uses a different pair to set position. For coordinates (−3, 50) and reference (0.5, −3), the node receives (−3.5, 53). A missing reference leaves the original coordinates.

J12-20260 separately formats a **single signed number** through a four-byte narrow buffer. An oversized test value of 1000 produces `100` at the text request. Compare this with the [two-digit minimum](../weapon_hud/numbers.md) and the [inventory-selected number](count.md). A shared text receiver family tells you little about width, units or source identity.

These controls intercept message binding or the final text request. LXF014 and LXF003 describe the later replacement and bank operations.
