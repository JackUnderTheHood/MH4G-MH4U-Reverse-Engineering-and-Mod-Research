# Visibility and segment queries

Start with the two eligibility masks. Compare the caller, area, distance and query conditions before tracing a selected target.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which actors enter a candidate mask?](candidates.md) | `SNF001` Refresh immediate masks and seed candidate timers | 26 |
| [Planar reach, angle wrap and the height exception](geometry.md) | `SNF005` Gate a candidate by planar distance, bearing, height and pitch | 13 |
| [From an owner to a world segment](segments.md) | `SNF008` Prepare an actor-qualified segment query | 21 |
| [Two collision filters with different continuations](callbacks.md) | `SNF016` Filter a direct collision record before a callback | 16 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/sensing.tsv) · [field widths and region offsets](../../fields/sensing-values.tsv)

[Offline checks](../../tools/README.md) · [`sensing_probes.py`](../../tools/sensing_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
