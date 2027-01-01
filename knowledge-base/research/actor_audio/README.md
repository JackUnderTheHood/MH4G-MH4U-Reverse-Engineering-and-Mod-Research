# Actor sound requests and voice cleanup

Resolve a sound link, compare four row writers and trace the three different ways a command or voice can be stopped.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [From an actor to a pending cue](events.md) | `SQF001` Queue a vector and an owner for an actor cue | 19 |
| [Stop a matching voice without losing the wrong link](release.md) | `SQF011` Visit active sound voices matching up to three filters | 23 |
| [A fade can reach zero before it finishes](levels.md) | `SQF021` Read one of nine service links | 29 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/actor_audio.tsv) · [field widths and region offsets](../../fields/actor_audio-values.tsv)

[Offline checks](../../tools/README.md) · [`actor_audio_probes.py`](../../tools/actor_audio_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
