# Which step did the overlay see?

A main frame first saves the existing delta and that delta divided by the target rate. The clock then computes a fresh step. The renderer manager receives its first call after the update returns. A reader using the saved quotient can therefore disagree with a reader using the current step in the same invocation (TKF007–011).

## Two entries in one old range

| Test | Japan | USA | Europe |
| --- | --- | --- | --- |
| Compare the saved identifier | 0x0062D86C | 0x006442A4 | 0x006442CC |
| Update frame timing | 0x0062D8C0 | 0x006442F8 | 0x00644320 |

The first entry returns zero on equality and minus one on mismatch when its service succeeds. The second has its own prologue 84 bytes later. The call from J12-19069 enters the second one directly. This corrects the old placement of LF032 and explains why CF019 used a later address. Both addresses remain searchable through J12-12540. The US timing name in the pinned symbol list is `sMain::updateFrameTiming` (TKF014–016).

## Reproduce the difference

[The test](../../tools/main_probes.py) uses a synthetic frequency of 60,000 ticks per second, an origin of 60,000 and a rate of 60. It puts 2 in the previous step. With a second sample 3,500 ticks after the origin, the stored quotient remains 2/60. The new step is 3.5 at ordinary speed. The elapsed counter has only 58 whole milliseconds and three whole steps. These are separate measurements (TKF023–028).

| Elapsed ticks in the timed control | Result at unit speed | What changes |
| --- | --- | --- |
| 1,000 | 1 | The ordinary pacing target is met. |
| 3,500 | 3.5 | The calculation retains a fraction. |
| 20,000 | 16 | The ordinary limit clips the step. |
| 100,000 | 16 | The extreme threshold requires a strictly larger value. |
| 121,000 | 1 | The excess accumulator gains 120. |

At the start of a timed step the difference between the produced and consumed budgets is divided by the tick frequency. If the result is too small, the path can request a delay and read more ticks. The stub records the request without sleeping. The fixed branch uses one in the controlled cases. In the timed branch the extreme-step check precedes the ordinary cap. The consumed budget advances before applying global speed. For example, clipping to 16 followed by a speed of two gives 32. A zero speed can still advance the budget (TKF029–037).

The experiment changes the pacing limit to 120 and independently changes the drop threshold to 2, the ordinary maximum to 1.25 and the speed to 3. The same ordering holds. The comparison helper, origin, timestamp and sample-difference fields have different scales. Converting two long-running timestamps to floats before subtraction can erase a small tick difference. Keep the raw tick difference for this check (TKF038–043). The conversion probes cover signed and unsigned division, rounding and truncation at the register boundary (TKF017–022).

A controlled step says nothing about whether a player task ran, whether the overlay accepted a hit, or which stereo eye reached a display. See the [Life Honing timer](../life/native.md) and the [historical HUD sample](../recovery/cold-composition.md) for the narrower live observations.
