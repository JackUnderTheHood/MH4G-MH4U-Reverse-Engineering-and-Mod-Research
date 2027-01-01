# Guard conditions, event identity and collection

Check the action, equipment, relative heading and alternate guard paths. Trace the actor pointers and event serial to the receiver before attributing a contact.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [When a guard becomes eligible](facing.md) | `GEF001` Check guard state, equipment, bearing and alternatives | 14 |
| [Locate the two embedded events](records.md) | `GEF003` Set up player work and both embedded contact events | 18 |
| [Original source, effective owner and serial](identity.md) | `GEF008` Issue an event serial below 60000 | 15 |
| [Follow one contact into the receiving object](receiver.md) | `GEF011` Append a serial to the receiver history | 17 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/eligibility.tsv) · [field widths and region offsets](../../fields/eligibility-values.tsv)

[Offline checks](../../tools/README.md) · [`eligibility_probes.py`](../../tools/eligibility_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`geometry_probes.py`](../../tools/geometry_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
