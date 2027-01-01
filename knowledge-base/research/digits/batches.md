# How numbers occupy the command builder

[packet_policy.py](../../tools/packet_policy.py) checks the linked v1.2.8 planner, every draw in each admitted synthetic list, the native memory copy and the regional finalizer. See DRF050–DRF076 in [the evidence table](findings.tsv). The test runs with synthetic list ownership and modeled locks. It makes no service request.

## Work out the cost before touching the queue

Start with [a live packet](labels.md). Skip an amount outside 1–32767 or a transparent value. A pulse may add one instance before the outlines. Each number contributes the visible outlines from left to right, then their matching fills. The most the frame can hold is 64 × 11 = 704 glyph instances of 36 bytes.

* Use the five weight banks and per-digit crop. Compact bounds are selected when the effective sample scale times the larger number scale is at most 2.5. At the linked layout's factor of five this includes the 0.5 test case. The menu starts at 0.6 before the style factor. The artificial compact test does not imply a menu option.
* An ordinary tile is twice the sum of ten times the weight and the digit, plus one for a fill. A pulse uses tile 100. In these inputs both critical signs use the same A8 mask. Color supplies the violet difference.
* The outline uses `#101010` with the original opacity. Fill and pulse use their source color. When only one digit is visible, its fill directly follows the copied outline and can reuse the geometry in the same list.
* Budget 86 fixed words per list. Add 20 words per draw, two for the first color or each new color, and 24 for a pulse. Subtract six for reusable geometry. Stop before exceeding 1,016 words. Begin the next list with its own color and geometry. Replay the touched saved state without repeating the previous draw.

The dry plan contains 36 range slots, 36 byte counts, the list count and the end cursor. Each range gives a start, body length and sealed length. In the admitted layouts the cursor after the body needs another 24 bytes if bit 3 is set and 32 otherwise. Check all occupied and unused records up front. Keep one more 28-byte record for the following stock transfer.

## Compare the plan to the game

[J12-25469 and J12-25492](../damage/plugin-rendering.md) receive control from the plugin. The first copies the planned body. The second seals it. Compare kind one, starting address, sealed length, four clear words, updated cursor, record count and terminator. A 17-point test contribution makes four draws in a 680-byte body and advances 704 bytes. The 64 five-digit labels with a visible pulse need 18 records in this fixture.

Per profile the 33 successful transfers contain 12,432 draw triggers across 328 lists. The observed savings are 644 geometry uploads and 6,858 paint updates compared with setting both before every draw. All 1,277,120 bytes of reserved space are accounted for, including 202 short and 126 long seals. This measures CPU work and queue use. It supplies no timing, image quality or receipt measurement.

## Three distinct failure points

1. Invalid source bounds can return before the pending pose is consumed. At the later checks a bad generation, stamp, prior command stream, bank, spare word or capacity can consume it without copying any list.
2. Changing a spare word during the first finalizer leaves one published record. The sticky fault prevents further submissions, including a fresh request. The mesh cursor does not advance. Do not retry the entire batch as if nothing happened.
3. A normal finalizer result still leaves completion unproven. Preserve the [older saved-list and retirement failures](../damage/plugin-rendering.md). The last reference needs its own receipt. Reusing a same-size buffer or a familiar pointer is insufficient.

The [surface transfer study](../screens/frames.md) describes an earlier native command layer. Its type-ten operation is distinct from the type-one list records tested here.
