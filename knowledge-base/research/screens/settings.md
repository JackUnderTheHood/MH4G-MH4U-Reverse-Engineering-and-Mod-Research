# Know whether the getter reports an edit or the live setting

On the device, +0x6BA8 holds requested changes and +0x6BA4 holds the applied state. All eleven tested setters change the request. Only the first six getters read it back directly. Enter the method at the [regional address](../../regional/display-controls.tsv), including when the old function range starts somewhere else.

| Property | Mask | Getter |
| --- | ---: | --- |
| mVSyncEdit | 0x1 | Request |
| mUpsideToTopEdit | 0x8 | Request and nonzero +0x6C28 |
| mYFlipEdit | 0x10 | Request |
| mParallelRenderingEdit | 0x100 | Request |
| mTripleBufferRenderWaitEdit | 0x4 | Request |
| mULCDEnableEdit | 0x40 | Request |
| mDitherDisplay0 | 0x100000 | Applied |
| mDitherDisplay1 | 0x200000 | Applied |
| mProfileRFPS | 0x400000 | Applied |
| mFSAA_2D | 0x400 | Applied |
| mParallelExecute | 0x200 | Applied |

For every pair the probe independently sets the old applied bit, old request, new value and extra prerequisite. A nonzero input of five behaves like one. Other bits in the request and the complete live word remain unchanged by that setter. The dither consumer J12-21268 also checks a common enable at +0x6E2C.

For example, the Japanese ULCD reader at 0x00CEED94 is 0x170 bytes into the historical range beginning at J12-24500. Its writer at 0x00BDC668 is 0x78 bytes into J12-21249. The main entries serve other purposes. The callbacks are individually indexed in SDF110–120 and SDF130–140. They add no extra canonical Japanese functions.

## Apply and recheck

J12-25484 returns true for a positive configuration float with no inhibit byte. J12-21272 incorporates the result as bit 24, clears stale change markers in the request and updates active state. A change to bit 24 marks bit 25 for one application. A change to bit six marks bit 26. Both disappear at the next unchanged application. A separate change callback receives the sampled Boolean when bit 24 changes.

J12-21277 arms request bit 28 and supplies a countdown at +0x8A6C. The request persists on positive ticks. The zero step completes it. The replay tests zero through three without assigning a duration in seconds.

To diagnose a dim GP ring, compare [the submitted upper pair](buffers.md), the [optional emission](../optics/treatment.md) and the [original visual observations](../ring/presentation.md) independently. Reading the ULCD property tells you what was requested. It does not tell you which surfaces were submitted.
