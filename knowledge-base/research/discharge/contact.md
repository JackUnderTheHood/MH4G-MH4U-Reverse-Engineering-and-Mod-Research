# Two contact slots and two feedback bits

The two entries start at weapon work `+0x358` with stride 152. Byte five must equal one and byte six must differ from 255. `J12-19442` chooses the higher qualifying byte. `J12-19745` instead asks whether either usable entry carries bit six of byte `+0x95`. [The ordinary phial submission](../bursts/target.md) uses first success, giving the same pair of markers three different meanings.

The post-selection rules matter. A zero can become two with selector 18 or 270 unless the tested slot flags intervene. Selector 19 can change two to zero when the halfword at work `+0xBC` is divisible by three and the earlier condition allows it. A late override tests a work flag and a level threshold. The controls test the unmodified maximum separately from these changes.

`J12-22966` checks action code and selected value. A qualifying result can set bit `0x20` at work `+0xE8` without sending a request. Only when both `0x20` and `0x40` are clear can a positive time input and crossing enable the fallback. A previous `0x40` by itself still permits a primary attempt.

Use a marker, a rejected slot byte, and a request counter together. A changed latch alone does not identify a successful hit or a visible effect.
