# When the plugin draws into a CPU buffer

For v1.2.8 the software path still consumes numbers produced by the upper HUD callback. It bypasses the [native command-list insertion](batches.md) when `softReason` selects a readable linked atlas and the software consumer. Repeating a successful native finalizer test cannot diagnose this path.

Use [soft_policy.py](../../tools/soft_policy.py) with the six pinned local profiles. The test feeds a separate CPU raster with the linked glyphs, mesh and atlas. [The geometry checks](../../tools/packet_policy.py) independently cover the preceding layout. No image or mask is exported. See DRF080–DRF089 in [the evidence table](findings.tsv).

## Frame ownership and freshness

`BoxPostDigits` copies only the live prefix while it holds the transfer flag. A busy post keeps the previous data. An empty or oversized count clears availability. `BoxDrawDigits` requires software mode, an upper screen and the same enabled generation. A matching packet at 33,513,982 guest ticks since posting passes. One more tick fails and clears availability. A fresh snapshot can be reused on successive callbacks.

The callback makes its own screen descriptor. The tested flags start at +0 and +1, followed by left and right pointers at +4 and +8, column stride at +12, bytes per pixel at +16 and a format byte at +20. These are offsets within the tested ABI. Recheck the framework before changing them.

| Format | Bytes | CPU rule |
| --- | ---: | --- |
| 0 | 4 | ABGR bytes. Preserve destination alpha |
| 1 | 3 | BGR bytes |
| 2 | 2 | RGB565 |
| 3 | 2 | RGB5A1. Preserve the low bit |
| 4 | 2 | RGBA4. Preserve the low nibble |

Modes `0x22` and `0x42` with a reported three bytes per pixel and stride 480 need a local correction to two-byte RGB565. No other tested discrepancy receives that repair. Require at least 240 times the effective bytes per pixel and at most 4,096 bytes per column. The left address must be present. Check wraparound for each used surface. A null or identical right address leaves one write. Distinct stereo spans must not overlap, even by one byte.

## Reproduce the writes

Sample at pixel centers. A pixel at logical (x,y) uses `x × stride + (239 − y) × bytesPerPixel`. Interleave the low three X and Y bits within each eight-pixel tile. Decode A4 for the digits or A8 for the pulse. Round mask opacity times ink opacity to the nearest 255th. For each packed channel mix the existing and incoming values in that channel's own precision.

Each profile compares 71 full buffer pairs, including guard bytes and padding. Of these, 21 take the corrected-format path and 29 write distinct right buffers. Tests include clipping, different eye backgrounds, weight changes and both pulse signs. The joined 17-point sample in mode `0x42` reaches indicator 78. Its tens digit records HUD progress and its units record the highest screen stage in the interval. Six means an ordinary write, seven a corrected `0x22` write and eight a corrected `0x42` write. The value can persist through an empty callback.

The [earlier Japanese New 3DS report](../damage/plugin-rendering.md) in DF277 covers a separate build and one observed correction. These CPU comparisons cannot extend that observation to another device, region or release.
