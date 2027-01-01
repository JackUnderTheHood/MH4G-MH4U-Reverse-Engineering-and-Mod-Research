# Companion actors and local ownership

Check both slots during admission and teardown. Compare a typed companion actor with its direct event and its region-specific count mirror.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which Palico owns the event](slots.md) | `CMF001` Initialize the two-slot companion manager | 6 |
| [Admitting a quest companion](roster.md) | `CMF005` Admit matching quest companions into the manager | 25 |
| [From the actor table to the event argument](actor.md) | `CMF008` Construct the local companion actor and its work | 8 |
| [Count, slot and resource lifetimes](release.md) | `CMF011` Check companion status and retire stale slots | 32 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/companions.tsv) · [field widths and region offsets](../../fields/companions-values.tsv)

[Offline checks](../../tools/README.md) · [`companions_probes.py`](../../tools/companions_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
