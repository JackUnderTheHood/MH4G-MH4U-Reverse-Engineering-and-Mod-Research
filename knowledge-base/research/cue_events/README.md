# From a cue ID to a spatial sound command

Check ownership, token selection, priority and listener distance. Compare SCST response curves with the original readers and selectors.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [What a registered sound event proves](dispatch.md) | `CUF001` Dispatch pending actor sound events | 5 |
| [Decode the cue before changing its priority](attributes.md) | `CUF004` Read one of sixteen sound request attributes | 24 |
| [A distance test and an attachment can use different positions](position.md) | `CUF016` Queue a cue attached to an owner slot | 10 |
| [SCST sound curves from bytes to the native response](curves.md) | `CUF020` Evaluate sound response mode 0 | 21 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/cue_events.tsv) · [field widths and region offsets](../../fields/cue_events-values.tsv)

[Offline checks](../../tools/README.md) · [`cue_events_probes.py`](../../tools/cue_events_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`sound_curves.py`](../../tools/sound_curves.py) · [`resource_streams.py`](../../tools/resource_streams.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
