# A published graphics owner can still be incomplete

During `J12-14092` the global points to the new owner before the four tested memory requests. The capacities in R1 and R2 result in requests of four and eight bytes per unit respectively. Two additional requests are 98304 bytes each. The test records the global at these calls. A pointer check alone is too early for a mod to assume that the defaults are ready.

The owner stores the result of the 104-byte inline state construction at `+0x380`. The order includes the call to `J12-14080` before the two helper results at `+0x370` and `+0x37C`. Follow [the original publication trace](../history/text-and-textures.md) for the Japanese addresses.

## Default resources

The first three requests go to a manager method. The original Japanese evidence identifies a system font, default cube and icon. The first two results can supply a graphics child at `+0xD0`. With all three requests returning null, the synthetic default texture path still proceeds.

| Owner offset | Width by height | Source code | Bytes |
| --- | --- | ---: | ---: |
| +0x338 | 8 by 8 | 6 | 64 |
| +0x33C | 8 by 8 | 10 | 128 |
| +0x340 | 8 by 8 | 6 | 64 |
| +0x35C | 8 by 8 | 6 | 64 |
| +0x360 | 8 by 8 | 3 | 256 |
| +0x348 | 32 by 32 | 6 | 1024 |
| +0x354 | 512 by 1 | 13 | 2048 |

The first six requests leave six transfers on the test queue. For `+0x348` the seed is 12345. Repeating the seed and reading byte one of each successive random word reproduces all 1024 staging bytes in memory. Only the comparison is retained. The last resource has its own 256-row lookup structure.

The owner test intercepts default setup, the two helper calls and subscriptions. A separate test executes the default setup with controlled manager and memory results. This split avoids treating service execution or screen output as observed.
