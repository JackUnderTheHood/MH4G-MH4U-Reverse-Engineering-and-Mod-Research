# Birth requests, available slots and completion

Use the transform delay at `+0x11C` before treating a silent generator as a failed binding. The two schedulers start at generator state zero, clear their counters and use the halfword at `+0xDA` as the timer. State one waits. The local time at `+0x80` stays at zero during the initial delay.

* `J12-05855` requests a single birth when the delay is spent.
* `J12-05845` can request a batch. With the tested fixed range, the low count at shared descriptor `+0x48` supplies the request. There is a separate keyed route. Its clock can be generator time, owner time, related owner time with a fallback, or the service time.
* `J12-05790` and `J12-05822` use distinct interval ranges at `+0x50` and `+0x54`, deltas at `+0x58` and `+0x5C` and separate progress values. A zero delta uses a draw. Otherwise truncate base plus progress, clamp to the inclusive bounds and advance progress only when in range.

With delay one and a three-unit opening interval, the fixed batch test waits on the first call, emits on the next three and then stops. A zero interval can decrement to 65,535. The experiment follows seven updates per sequence. It does not infer that the generator survives an entire wrap.

## What was actually accepted

`J12-05929` toggles two bits, calls the preparation slot and chooses the single route only for schedule mode one. On each request it takes the first free node and passes a fraction based on the request ordinal divided by total requests. The tested capacity is two.

| Ordinary request | Initialization | Attempts | Admitted | Fractions |
| ---: | --- | ---: | ---: | --- |
| 4 | Success | 2 | 2 | 0, 0.25 |
| 4 | Refused | 4 | 0 | 0, 0.25, 0.5, 0.75 |
| 2 | Refused | 2 | 0 | 0, 0.5 |

A failed initialization returns the slot to the [free chain](slots.md). The controlled initializer records each pointer and fraction. It alternates two slots on repeated rejection. The generator subsequently invokes its update slot. With no visits and the activity and stop bits set, it can clear the low three bits and return zero. Check the [release run](release.md) for the actual model initializer and updater.

Both schedulers have 27 sequences of seven calls per image. Twelve additional capacity controls separate exhaustion from rejection. The [tests](../../tools/envelopes_probes.py) also cover end states five and six, including a prior high stop bit.
