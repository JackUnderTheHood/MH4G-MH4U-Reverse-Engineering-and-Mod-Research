# Two timer paths and a surviving request bit

Take the stack delta as signed. Both categories filter raw selectors `0x51, 0x54, 0x55, 0x56, 0x57, 0x68, 0x7B` and the native action exclusion for group 11, group 14 or pair (12,255). The probe exercises each selector, adjacent values and each action condition.

## Category 17

Below 150, preserve a larger value at state `+0x7AC0` or write 7200, and set bit 3 at `+0x7E19`. The native comparison uses signed integer ordering of the stored float bits. This description applies to ordinary finite values. At 150 or above, assign 14400 and set bit 6 instead. An initial 15000 distinguishes replacement from a lower bound.

## Category 18

First set bit 1 at state `+0x418`. This write survives a subsequent rejection. In addition to species and action checks, the common body rejects bit 30 at `+0x1B4` and bit 5 at `+0x7E80`.

| Delta | Entry | OR at `+0x7A38` | OR at `+0x7E19` |
|---|---|---:|---:|
| Below 150 | J12-16097 | 1 | 4 |
| 150 to 179 | J12-16371 | 4 | 32 |
| 180 to 199 | J12-16332 | 2 | 16 |
| 200 and above | J12-16427 | 8 | 128 |

The lowest case falls through the old function boundary after unwinding. Three small entries tail to J12-16332 plus twelve. Calling them directly avoids the first request write. On acceptance the common body preserves a positive `+0x7A34`. Otherwise it clears `+0x1FC` and writes 3600 to `+0x7A34`. See `VTF028` and [the ecology consumers](../ecology/README.md). The constants establish stored amounts. No new timing or gameplay observation was made.
