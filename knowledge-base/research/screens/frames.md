# Distinguish the queued display pass from the next surface transfers

J12-21279 reaches J12-21243 on the parallel execution route and then prepares the next transfers at J12-21241. J12-21243 also works as a direct queue consumer. It needs device +0x8AB0 set. When the byte is clear the tested path neither presents the old surfaces nor applies the requested settings.

1. J12-21258 submits the selected upper and lower slots under the current flags and saves the submitted indices at +0x6E10.
2. J12-21243 advances the enabled slot indices at +0x6E00. With bit one clear it toggles zero and one. With bit one set it cycles through zero, one, two, zero.
3. It clears the queued byte and reaches [settings application](settings.md). The new flags can affect the next transfer choices.
4. J12-21241 builds a separate list. Device +0x6BB4 receives the key pointer and +0x6BB8 the operation count.

Upper selection uses +0x8AB1. Lower selection uses +0x8AB2 or an independent display mode of four, five or six. The triple-buffer wrap controls vary both enable bytes and the neighboring override modes three and seven. A disabled slot stays at two. Each active one returns to zero.

## Decode the next list

J12-11697 emits a 32-byte type-ten transfer. With the upper display enabled, active bit six allows a second upper transfer when the context has +0x1BC bit seven or the view manager byte at +0xE08 is zero. In that case J12-11682 inserts a 144-byte type-eleven record before the second transfer. Lower selection is independent. Y flip is carried in byte 20 of the transfer on this path.

For both writers let `a` be the word at context +0x1B8 and `b` the word at +0x1C8. The first key word is `((a & 31) << 27) | ((b + (a >> 5)) & 0x07FFFFFF)`. The next word points to the record. Context +0x34 points to the key array and +0x38 counts entries. Advancing this array establishes a producer result. A [published eye pair](buffers.md) uses a different condition.

## Avoid confusing two parallel options

Bit eight controls an additional handover step in J12-21250. Bit nine gates the active-half selection in J12-21264 and the direct submission in J12-21262. J12-21253 tests bits one and two together for per-display waits. The [CPU suite](../../tools/stereo_probes.py) records requested waits and toggles each option independently. It substitutes time, service and synchronization endpoints, so the result says nothing about the duration of a stall.
