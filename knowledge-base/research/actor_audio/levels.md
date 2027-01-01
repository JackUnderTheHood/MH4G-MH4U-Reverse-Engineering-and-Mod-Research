# A fade can reach zero before it finishes

Track service `+0x169C` contains five rows of 20 bytes. `SQF022` looks for a first byte equal to **one**. `SQF025` handles **any nonzero value**. The latter uses the slot at `+4` to look up one of nine links. An invalid index skips the stop request but still resets an occupied row. The active event bank has a third predicate. Any nonzero first byte there keeps the fade busy.

While elapsed time is below the duration, `SQF032` adds the step and computes the remaining fraction. In the four-step case a duration of 8 and a step of 2 give 0.75, 0.5, 0.25 and zero. One service byte at `+0x1C` supplies the second output. The adjacent byte supplies the other four. Each is scaled by one seventh and the remaining fraction. Check `SQF067–071` for addresses.

The call that crosses the duration requests cleanup, drives the factors to zero and still returns zero. A call that **starts** at the threshold checks both busy predicates. Only an idle case clears the state, requests the full cleanout and returns one.

The five writers take a linear factor in S0 or convert decibels when R1 requests it. Finite tests cover both sides of the -96 dB cutoff, negative linear input and saturation at the float encoded by `0x3FFF65FE`. The observed conversion above the cutoff is `10^(dB/20)`. No channel label, actual loudness or mixing behavior follows from these stores.
