# What happens after a sound call

Trace AUF013–018 in order. The [producer and consumer tests](../../tools/sound_probes.py) use the three stock programs, synthetic records and intercepted lock and resource services. No player session or mixer is attached.

## Reserve, publish and drain

1. J12-21007 takes a manager, a request resource, an ID and an actor token. The wrapper supplies command kind one and two extra words from its caller.
2. J12-20811 locks the producer structure at manager `+0x8FD8`. The primary ring starts at `+0x78D8` with 64 slots of 64 bytes. Compare the next reservation with the read cursor at `+0x9030`. The ring holds at most 63 pending entries under this convention.
3. If full, the producer unlocks and returns. It leaves the slot and reservation unchanged. Otherwise it advances `+0x9034`, unlocks, clears the old slot via J12-20975, updates references and fills the command.
4. J12-20835 drains from the read cursor to the published end at `+0x9038`. The publication step is supplied explicitly in the joined test. Nothing here establishes a thread schedule. The second ring at `+0x88D8` has 32 positions with a 56-byte stride and distinct cursors.

The [publication test](../audio_publish/queues.md) now executes the intermediate update in all three programs. A second series covers the [conditional worker and suspension masks](../audio_publish/worker.md). An [event comparison](../cue_events/dispatch.md) shows why registration can survive a refused command.

The earlier 36-byte event slot in [the GP history](../ring/audio.md) feeds a different stage. Only the first ring above uses the 64-byte command. Its request, ID and actor occupy `+0`, `+4` and `+8`. The kind is at `+0x0C`. Check the held resource at `+0x34` when following a pending command. The reset releases non-null references at `+0x34` and `+0x38`, but leaves `+0x28` and `+0x2C` intact. The producer overwrites both on success.

## Look ahead for overrides

J12-20867 scans the pending primary range. Kind six can supply a priority or tie option through parameter 16 or 17. A null request and all-bits-set IDs or actors are wildcards. Byte `+0x30` controls whether the override persists to a successor. These values influence admission after the [bank range check](banks.md).

The consumer uses the [current row](requests.md) to read the signed next ID. A minus one, direct self-reference or a failed lookup ends the chain. The callback context keeps the first request ID even after a successful transition. With manager `+0x9010` equal to zero the first lookup still happens. A synthetic three-row cycle with a budget of three executes four lookups. The measured stock tables had 24 absent successor IDs per region and no multi-row cycle reached by the checked nonzero modes. These are structural observations.

## Stop an existing voice

For request modes two and three, J12-20840 receives a stop option of one or zero respectively. The filter considers active and pending states. Depending on mode, it checks signed tags, request identity and an actor token. A direct stop writes state two. A deferred path may set the low bit at voice `+0x270` or call a voice method. Read [voice admission](voice.md) before diagnosing a missing cue from the queue alone.
