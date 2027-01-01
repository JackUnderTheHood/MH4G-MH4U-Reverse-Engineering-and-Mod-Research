# From one contact to one queued label

Use [damage_policy.py](../../tools/damage_policy.py) to run the v1.2.8 observer with a stock CPU example. The two guests have separate address spaces. The first supplies snapshots of a real code path with synthetic actors. The second executes the linked plugin with those registers, stack bytes and a small set of objects. It translates the stack location and preserves the 24-byte gap. Process reads use the supplied memory. Locks return immediately and the relevant feature gates are set in advance. This tests the policy after admission. It cannot test hook installation, thread contention or the screen.

## The two snapshots

1. At J12-21199 +0x1AC check the saved caller from J12-21208. Copy the event after the latch, including target, point and ID. The displaced load must still supply the victim state.
2. At J12-15955 +0x44 check the return to the same resolver. The resolver stack begins 24 bytes above the ledger frame. R0 must equal R5 + 2 × R6. R4 supplies the amount. Check the old ledger load and the continuation separately.
3. Take one event through the adapter. A [shot for 62 against 18 HP](../impacts/settlement.md) still yields **62**. The native HP helper later writes −44, 0 and 0.

The ordinary control allows amounts 1 through 32767 and slots 0 through 7. An unexpected caller can return before consuming the associated contact. The next eligible call with that key can consume it once. The next attempt in the hunter control still gets a number but has no valid position or serial. [Mode eight](fallback.md) requires a qualified contact. A change of capture generation during the zone read prevents publication.

## Which number gets a gold label?

Per profile the resolver supplies nine flag and mode combinations, eight zone samples and four affinity controls. Each of the 288 transfers checks the amount, zone, style and exact point. Of these, 96 deliberately put 110, 150 or 160 in a selected column. The linked adapter marks the zone unknown (255) and preserves R4. This is relevant when looking at the [stock rows](../impacts/physical.md).

An ordinary shot reads column two. For mixed `0x21` the direct reader control also varies the source byte, the restriction to physical channels and a stack byte. When shots are allowed and the source is neither 1 nor 4, the tested row gives 36. Otherwise a channel of zero, one or two yields 44, 50 or unknown. Do not infer those flags from the [older visible case](../damage/source-recognition.md).

| Fixed layout input | RGB and scale at age zero |
| --- | --- |
| Ordinary or positive critical, unknown or below 45 | White `#FFFFFF` at 1.0 |
| Same styles, known 45 through 100 | Gold `#FFD700` at 1.25 |
| Negative critical | Lavender `#B58AFF` with the same size test |
| Shell, phial, element and the enum named `FixedGold` | Orange `#FF8C32` at 1.25 |
| Poison and Blast | `#D08BFF` and `#70E85A` at 1.25 |
| Monster source | Light blue `#83D6FF` at 1.25 |

The packed color puts red in the low byte. A value ending in `00D7FF` therefore means gold. Positive and negative critical accents start at +1 and −1. The positive accent control falls to zero halfway through the lifetime. Disabling only critical capture leaves the hitzone. Disabling only hitzone capture leaves the critical style.

For an eligible elemental phial, single bits `0x10`, `0x20`, `0x200`, `0x40` and `0x80` select the five element columns in that order. The ambiguous, absent and excluded-mask controls fall back to the common explosion style. A style name alone cannot tell us which amount was actually committed.

## Count the right queue

The pending queue holds 128 private 24-byte packets. A successful take constructs a 32-byte public event. The layer holds 64 labels. Offer amounts 1 through 129 without draining. Admit 1 through 64, then append 130 through 193. The next groups contain 65 through 128 and 130 through 193 in that order. Only 129 was dropped. The test clears or expires a layer between batches.

A full layer still refuses a label at 1,099 ms and has room at 1,100 ms across a clock wrap. The fixed layout sweep checks 64 lanes and seven ages. The last 330 ms fade the alpha and move the label up by 24 units over the interval. Those values describe the layout calculation. For glyphs and submission, continue with the [earlier display studies](../damage/source-recognition.md).

See PJF040–048. All six package profiles run the same comparisons. The three Azahar runs use one universal image with different regional bindings.
