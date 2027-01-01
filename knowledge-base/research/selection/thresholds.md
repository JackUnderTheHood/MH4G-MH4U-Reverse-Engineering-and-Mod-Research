# What happens when several candidates qualify?

Use J12-15949 for the decision and J12-15912 for the clear. In the tests, S is the state pointer at actor +0xE28. The step lives on the actor at +0x14. The test supplies a coherent script table and a separate cursor. SEF001 to SEF020 cover these cases.

## Try a counterexample to maximum selection

Set +0x1D9 to 1. Clear +0x34C and both eligibility bytes. Put 20000 in primary slot 0, 35000 in primary slot 3 and 45000 in secondary slot 1. Give program 3 a valid first entry. All three words qualify. The observed result is index zero. Increasing the other two does not give either of them priority.

Remove program 3 and repeat. The same primary write can be followed by a secondary write. The final result is now one. A return observer would miss which set supplied that byte. The loop covers all 63 nonempty threshold masks with the directory present and absent. The amounts above 20000 deliberately exceed the cap in one native producer to distinguish the comparisons.

| Read from S | Tested behavior |
| --- | --- |
| +0x330 then +0x340 | Four then two signed word comparisons against 20000. Each crossing contributes one bit. |
| +0x290 then +0x292 | Intersect with the two eligibility bytes. The first helper sees the primary intersection. If it declines, the secondary helper can run. |
| +0x34D | One on a successful tested helper path. The helper can report success even without a new selection. |
| +0x3E0 | Starts at 255. The fallback takes the first crossing in a set, even when that lane is absent from the eligibility mask. |
| +0x34E | A program 3 request can mark this byte and install entry zero. |
| +0x3D8 bit 1, +0x3DC | On expiry with a populated program 7, use +0x3E1 as the entry, clear the bit and leave the result at 255 in the isolated test. |

The [mask helpers](../operations/candidate-selection.md) search for program 5. Their order and sentinel writes differ from the fallback. The [descriptor author](../monsters/target-selection.md) also needs a selector on the stack. One result byte cannot recover the selected actor.

## Clocks and masks

J12-16142 follows record +0x50 and reads its first signed halfword. The probe changes that halfword independently of its neighbor and uses each of four lanes. J12-16363 runs the timer helper over the four floats at +0x354 and two at +0x364. With an incoming value of 0.5 and a step of 1 the timer reaches zero and clears the matching bit. With a step of zero it stays at 0.5. The species byte 0x59 bypasses the loop in all tested cases.

The stores to the masks are bytes. The expiry branch tests a halfword at +0x3D8. Older register views used wider containers. Preserve the neighboring bytes. Timer activation, threshold crossing, a permitted search and a subsequent attack each have separate evidence requirements.

## Recheck the selection context

J12-15948 allows a caller to skip a hunter state check. The area still has to match and the independent filter can reject. J12-16530 also takes a mode. With group 10, mode one and the other test fields zero, the full byte sweep admitted IDs 30, 34, 39, 53, 58, 64, 100, 126, 132 and 143. The other tests vary +0x554 and +0x7E80 in group zero. These results identify a predicate. A move name or sensory category needs independent evidence.

See [the ARM fixtures](../../tools/selection_probes.py) and [the program calls](continuations.md). The cases use three stock executables. No live duration, frequency or actor preference was measured.
