# Locate the clock inside the main service

The clock used by the Life Honing study and the object sampled during native HUD work share an owner. Start with the global pointer. Follow it again after every restart or replacement of the service. A timer reading does not identify a particular rendered image.

## How to recognize this owner

1. Find the base constructor from the main member writes, two tick calls and their conversion helpers. Look for a caller that also refers to the shader package name and stores its own service table. Check the main pointer cell against both constructors.
2. Follow the success branch backwards to the allocating factory. Check its argument size and alignment. The test in [main_probes.py](../../tools/main_probes.py) enables one allocator at a time. All 64 selectors return through that allocator. Failure leaves the main pointer and destination untouched.
3. On success the root acquires three successive tables. The base stores a target rate of 60 and a separate pacing limit of 3000. The derived setup sets the latter to 60. It writes the graphics child and sets a flag through it. Only this construction sequence supports treating the old timing object as the game main service (TKF001–006).
4. Read [the frame path](frame-step.md) at its own entry. The first child loaded on return is at +0x290. It receives three different calls in one tested frame. Matching a call to the same receiver cannot tell which phase it belongs to (TKF007–009).

| Check | Japan | USA | Europe |
| --- | --- | --- | --- |
| Game main factory | 0x00CE6ED8 | 0x00D045B4 | 0x00D04604 |
| Allocation in bytes | 848 | 856 | 856 |
| Observed success destination | 0x00ADE53C | 0x00AF55A4 | 0x00AF55F4 |
| Main frame | 0x00ADE220 | 0x00AF5250 | 0x00AF52A0 |
| First child load after timing | 0x00ADE268 | 0x00AF5298 | 0x00AF52E8 |
| Child with tested page flag | +0x2CC | +0x2D0 | +0x2D0 |
| Stored previous delta and quotient | +0x344 and +0x348 | +0x348 and +0x34C | +0x348 and +0x34C |

The Western programs add a GUI child at +0x2C4. They request 168 bytes and pass 2048 and 1024 to the child constructor. When allocation fails, the stored pointer stays zero. The frame tests use valid child pointers throughout. They see 41 virtual calls with the controlled helper results, including three calls on this extra child. Japan has 38 in the same control. Several later fields move by four bytes, while the allocation grows by eight. Do not shift every member by either number (TKF010–013, TKF044–045).

## How strong is the match?

The earlier Japanese observation connected the clock and HUD once (CF027–030). The three new tests follow stock CPU instructions with substitute services, selectors, time and buffers. They do not run a game loop, create a real graphics object or retire a frame. The saved label and current observation both matter.

The [pinned reference](../../regional/cross-reference/sources.json) supplies the US comparison names `sMain`, `sMhMain` and `sGUI` (symbol lines 62–66 and 124). There is a gap in its European coverage beginning at US 0x00AF5598. The measured factory tail and the coherent body in Europe are useful independent observations. The constructor row J12-19070 still requires a corroborating reference interval. Keep the factory and the constructor decisions separate. The earlier candidate review is [here](../regions/disagreements.md).
