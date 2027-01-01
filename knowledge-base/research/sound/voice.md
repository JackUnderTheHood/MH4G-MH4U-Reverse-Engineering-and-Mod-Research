# Which requests reach a voice

The consumer hands a candidate to a small callback which delegates to J12-20905 (AUF026). Its address is **inside** the J12-20910 inventory range. The callback and the inventory start must not be interchanged. The probe recovers the callback from J12-20867 and separately verifies the branch and manager reference. The function table describes the confirmed delegate at its own entry.

## Decide whether a slot is available

- A source pointer can lead to a readiness check. A missing source has a separate path that can admit an entry whose mode byte is nonzero. Test presence and readiness independently.
- J12-24454 tests the repeat restriction for a matching bank and ordinal. With the timed flag active, the condition is `interval + padding > current - previous` with unsigned arithmetic. Equality passes this particular gate. The pending-state branch uses nonzero padding. These tests do not convert the values to seconds.
- J12-20892 first looks for a voice with both state bytes clear. Stopped voices have a separate reuse path. Under the wildcard replacement search J12-20911 prefers the smallest priority, then the smaller sequence and then the earlier slot. The incoming priority must win or match with the tie option equal to one. See the [synthetic controls](../../tools/voice_probes.py).
- The manager stores capacity at `+0x9008`. Voice `i` begins at `manager + 0x18 + 0x3D0 × i`. This is an observed stride. The manager also owns queues and control data.

## Separate levels, pitch and ownership

J12-20959 initializes common state. J12-20984 resets the extended controls. J12-20978 releases request, bank and source in that order. A reset can leave references live. A release test must cover all eight combinations of present and absent objects.

On admission, the held request, bank and source occupy `+0x290`, `+0x210` and `+0x1FC`. The matching request at `+8` has its own purpose. The actor token goes to `+0x10`. The selected row ID, priority and admission order can be read at `+0x0C`, `+0x24` and `+0x30`. The pending byte at `+5` becomes one.

The two request gains become separate factors at `+0x70` and `+0x84`. Each uses `10^(dB / 20)` above the minus 96 dB cutoff. The second term also discards results below 0.001. For minus six dB both values are near 0.501187. The request pitch goes to `+0x78` in cents. J12-20988 can write a separate selector-dependent adjustment at `+0x284`. The [original rate study](../ring/audio.md) follows later conversion.

The three-region replay compared accepted and rejected source states and 240 gain, pitch and override combinations per program. It did not run a real audio device. A queued command, a prepared voice, a mixed sample and an audible cue are different observations. See [the release example](opening.md).
