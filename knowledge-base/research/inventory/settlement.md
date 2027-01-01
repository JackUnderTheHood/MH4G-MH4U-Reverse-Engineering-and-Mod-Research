# From item commitment to HP, stamina and a result request

Q15 reaches J12-19609 after commitment. Recheck the [linked moving-item policy](../qol/03-item-flow.md) separately. The direct tests here put an ID at work +0x586 and call stock settlement on a local synthetic player.

## Ordinary debit and savings

J12-13976 mode five admits phases 4–7 in the tested byte domain 0–7. This skips ordinary debit while allowing the sampled effect to run. Read the phase at manager +0xAD22 on JPN and **+0xAD24** on USA and EUR. A negative control based on the character displacement instead used +0xAD26 and failed the Western write guard. Keep the phase and character offsets separate.

Otherwise the selected 0x109 skill can save a use when the existing halfword at work +0xBC modulo 100 is below 25. The tested IDs 0x18 and 0x6C0 bypass that saving branch. The notification is a call with arguments 1, 0xBD, 0 to J12-19330, also used by sharpness. It is not a guarantee of a displayed message.

## Effect paths

- IDs 8 and 9 feed amounts 30 and 50 to J12-19472 in the tested path. Positive amounts can gain a tenth from auxiliary key 3, then a quarter from 0xC0 or 0x114, or lose a quarter from 0xC1. The increase takes priority. Each division truncates before the next operation. Compare 120 intercepted deltas with 120 calls through [the HP writer](../hunters/findings.tsv). From 90 with limit 150, a base 50 with both increases produces 68, stores 150 and raises a lower companion amount. A larger companion amount is retained.
- J12-19701 checks local ownership and selector 0xC7. Only then does it advance shared stream one and test divisibility by three. Success asks for +150 maximum stamina. The tested overshoot at 900 keeps the cap and writes 21,600 at +0x364.
- J12-19648 clears four counters for item 0x18. Its longer path also clears floats and a byte. Status flags have a separate ownership guard. The tested 0x18 and 0x6C0 branches finish with 1.7 and 1.5 at body +0x39C. Presentation services and the rate endpoint are intercepted.
- J12-19793 chooses 0x207 or 0x2AE using work +0xF0 bit 14. The request goes to J12-19338, also used for [mining and catching](../qol/02-gathering.md). Item and gathering cases share the motion entry without sharing all input conditions.
- J12-19759 forwards an effect request only to another slot in the same area on tested roster inputs. J12-19730 can clear a different flagged state and both of its bit-26 mirrors. A zero return from J12-19771 does not imply that the associated object was untouched.

## Two weighted results

0xF0 and 0xF1 bypass early debit. The later path needs local eligibility and an allowed phase for both debit and a result request. Even selector 0x109 does not save this delayed debit in the sampled state. Read the two table pointers at J12-19609 +0x203C and +0x2040. There are six and seven complete pairs of halfwords, then a standalone 0xFFFF. Each list of positive weights sums to 100. A remainder selects an interval by subtracting widths in order.

[weighted](../../tools/inventory_probes.py) expands the pairs independently and checks every remainder plus 100, 124 and 65,535 as input halfwords. It intercepts the call to [J12-20169](requests.md). This tests the selected ID and handoff. It does not establish a random distribution, bag admission or a visible receipt.
