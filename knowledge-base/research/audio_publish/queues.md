# Which sound commands can a worker read?

Start at [the producer study](../sound/queue.md). Its joined example manually sets the published end. `AQF007` adds the missing stock step. The [publication replay](../../tools/audio_publish_probes.py) calls the real producers and the same worker pass on both sides of that step. It supplies synthetic services and no active voices.

| Manager-relative state | Primary | Secondary |
| --- | --- | --- |
| Rows | 64 × 64 bytes at `+0x78D8` | 32 × 56 bytes at `+0x88D8` |
| Read | `+0x9030` | `+0x903C` |
| Next reservation | `+0x9034` | `+0x9040` |
| Published end | `+0x9038` | `+0x9044` |
| Producer lock address | `+0x8FD8` | `+0x8FE4` |
| Publication lock address | `+0x8FF0` | `+0x8FFC` |

## Two stops with nearly the same body

The [voice visitor](../actor_audio/release.md) calls J12-20974. The [track operation](../actor_audio/levels.md) calls J12-20812. Both forward kind three, a request, an ID, a token and a byte. The first calls J12-20811 and the second calls J12-20859. Check which reservation changes. A wrapper signature or a matching argument tuple cannot distinguish these two.

With a free slot in each ring the producers advance only the reservations. A worker pass leaves both rows pending. J12-20946 copies the two ends under separate locks. The next admitted pass releases the synthetic primary link and then the secondary link. Both read cursors catch up. The sweep pairs all 64 initial primary positions with secondary positions 0 and 31. The individual writer tests also cover every secondary position and every one-step refusal.

## Why a queue can become empty

Either suspension byte equal to one selects both purge operations. They walk to the **reservation**, including unpublished rows. The primary can release two links per row and the secondary one. The two words at command `+0x28` and `+0x2C` survive. Both purge tests start on the final slot and vary the entire admissible count. A drained ring and a purged one can have identical cursors.

Publication requires two clear bytes in the tested cases. A noncanonical value of two in the first byte can block it without triggering a purge. The clock-driven byte enters when clock word `+0x50` is zero and byte `+0x57` is nonzero. Follow [the hold reasons](worker.md) separately.

The same update checks a link within the payload. For kind 1 and selector 2, a present owner needs low state bits 1 or 2 in its word at `+4`. The other six states clear the command word at `+0x20`. Three neighboring kind and selector combinations preserve it. See [the actor cue](../cue_events/dispatch.md) and [attachment refresh](output.md).
