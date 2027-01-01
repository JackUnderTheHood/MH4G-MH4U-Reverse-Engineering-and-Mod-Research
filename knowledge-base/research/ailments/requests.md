# A visual timer can fire without a damage tick

Start at the [status probes](../../tools/status_probes.py). The tests intercept the request sinks and compare arguments. They cannot establish a visible effect, a sound being heard or any GPU result.

## Four clocks in the same state

J12-16394 checks several conditions in one pass. With a step of one and an expired visual delay, the controlled ordinary requests occur in the following order when all four conditions hold.

| Gate | Delay at state | Reload | Request and selector |
| --- | --- | ---: | --- |
| Mask 4 active | +0x7920 | 60 | 1003 and −1 |
| Mask 2 active | +0x791C | 90 | 1002 and −1 |
| Positive float at +0x7A34 | +0x7924 | 36 | 1006 and 0 |
| Positive float at +0x7AC0 | +0x7928 | 40 | 1006 and 1 |
| Last case with key 65 or 66 | +0x7928 | 120 | 1011 and −1 |

Hold the poison delay above one and cross a [damage period](ticks.md). The tick appears without a new bubble request. Reverse the two conditions to get the request without the tick. In these 256 combinations the request pass preserves the staged amount and makes no HP stores.

J12-16218 also uses +0x7920. For group ten action 100 the separate test reloads 90 and normally requests 1004. The active caller is part of the meaning of that field. For keys 17 and 18, action 100 in this test and action 97 in J12-16275 can build special requests. Both descriptor controls use joint three and local coordinates (0, 245, −63) with scale 2.5. The poison case selects group one and key 94. The action case uses group zero and key one.

## Which joint view did the caller request?

* The matrix accessor at JPN 0x00CE51C4 is a callable entry inside J12-24253. For a nonnegative input it uses the low byte to index the remap at actor +0x228. With a valid slot it returns the bank at +0x224 plus 168 times the slot plus eight. A negative input or absent remap returns the actor root at +0xB0.
* J12-19206 uses the low byte even for the tested negative values. Its position pointer starts 56 bytes into the slot. With remap value 255 the result is zero. J12-16105 retries position key zero and copies three floats plus a trailing zero. The test provides a valid fallback.
* J12-16506 compares the monster's area byte at state +0x14C against the entire session word at +0xC90. In a deliberately mismatched control, one and 257 compare unequal.

J12-16154 uses the blast part slot to select an attachment at header +16 plus 20 times the slot. Read a signed joint, three floats of local offset and one scale. The ordinary matching-area control builds a request with group one, key 129 and uniform scale equal to the stored scale times 0.7. A synthetic joint of −1 selects default values. The second recorded call carries key 63 and a position resolved through the position accessor. In another area neither request reaches the sinks.

AMF050–071 and the [per-title evidence](../../formats/enemy-damage.json) cover 872 attachment inputs in each edition. Keep the local offset, model matrix, world position, projected screen position and final rendered pixels as separate observations.

Continue through [the effect resource lookup](../effects/request-paths.md) and the [linked status observers](../effects/status-labels.md).
