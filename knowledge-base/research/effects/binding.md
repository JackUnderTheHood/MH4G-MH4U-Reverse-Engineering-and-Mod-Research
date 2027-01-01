# Which motion effect did this monster load?

Use [enemy-effects.tsv](../../formats/enemy-effects.tsv). A row starts with the selector from the actor. The parameter and command columns follow the [native lookup](../programs/binding.md). The next two columns give the numeric stems for the requested `emNNN_0` and `emNNN_1` members. An empty cell means there was no such name for that selector.

For example, **selector 115** uses parameter 115, command 40, primary motion effect 40 and secondary effect 41. Its two effect members are inside `em115.arc`. Searching for the actor number in a member name misses both requests.

## Follow the typed service

1. J12-13398 follows bundle +0x14 to a pair of names. It requests each available name with the MEF type and writes the results at monster resource slot +0x44 and +0x48. The command handle is separate at +0x5C.
2. J12-16112 uses the matched resource slot. It passes actor +0xC78 to J12-05402 with the actor and kind two. Inside that context the owner is at +4 and kind at +0x12.
3. J12-05405 assigns bank zero or one at context +8 or +0x0C. A replacement releases the old handle through J12-21153, clears the slot and retains a supplied handle through J12-21152. The same order applies with two equal pointers. Keep another reference before testing this case.
4. The retain path increments resource +0x48. The release forwards to manager virtual +0x48. Those two offsets have different bases. The control records the release call without simulating the resource manager's eventual destruction.

The two-bank tests use all 123 selectors with present and absent service results. The file audit then resolves each name in the effective archive with that selector and checks repeated copies for byte equality. A simulated resource view uses every [row](motion-rows.md) with its ID and reverse slot. The filters allow the row and a sink records the address that reaches J12-05410.

| Per edition | Primary bank | Secondary bank |
| --- | ---: | ---: |
| Selectors naming a member | 116 | 34 |
| Member stem differs from selector | 44 | 10 |
| Replayed key visits including reuse | 5,579 | 637 |

J12-05409 uses bank one for keys 2,000 to 8,999 inclusive. The other measured keys use bank zero. The boundary test places the **same** keys in both banks. It distinguishes 1,999 from 2,000 and 8,999 from 9,000. All 6,216 per-selector requests in each title reach the expected rows. This is a test of selection with the lane enabled. It does not imply every request occurs in a quest.

## Check the four retained slots

J12-05406 checks the low three flag bits of the owner and four retained objects. In the tested states only one and two stay active. An invalid owner clears the owner pointer and exits before examining the retained objects. The routine reads the first lane and count at +0x14/+0x15 and the mask at +0x24. A computed final lane of zero skips the scan. Kinds one and three stop after lane eight and kind two after lane sixteen. Kind one skips keys 200 and 201 outside session mode two. Kind two encountering 1100 clears the gate at +0x11.

J12-05409 checks the filter at +0x30 and compares the request with four IDs at +0x4C. A matching ID sets one byte at +0x70. A new request needs a bit at +0x2C. In the mode-two hunter test a matching ID with a missing object can rearm the lane. Treat repeated keys separately from repeated emissions.

The tail at JPN `0x00385E6C` handles four modes at +0x5C and pointers at +0x74. In mode two a kept entry subtracts a step from its timer at +0x3C. With step one, delays of zero, 0.5 and one reload 30 and resubmit. A delay of two leaves one. In mode one an unmarked held object loses bit 0x2000, reaches the retirement call and loses its slot pointer. Both end services are intercepted.

See MXF020–039 and MXF050–055, [binding_probes.py](../../tools/binding_probes.py) and [mef_links.py](../../tools/mef_links.py). The [status request path](request-paths.md) has a separate caller and key policy.
