# Charge Blade phials and shield requests

Follow two different object types and the type 3 child. Verify the remaining count and attachment path before comparing captured hits.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which object emits the delayed phials?](identity.md) | `BRF001` Pack a short request for type 0x1B | 13 |
| [Which slot sends the request?](target.md) | `BRF007` Submit at the first usable Charge Blade slot | 17 |
| [One update can issue one delayed child](emission.md) | `BRF011` Update the delayed type 0x1C emitter | 20 |
| [Following the type 3 child](children.md) | `BRF014` Construct the short form of a type 3 request | 32 |
| [Track requests in their own namespaces](cues.md) | `BRF020` Choose a positional sound for the phial source | 5 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/bursts.tsv) · [field widths and region offsets](../../fields/bursts-values.tsv)

[Offline checks](../../tools/README.md) · [`bursts_probes.py`](../../tools/bursts_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`ordnance_probes.py`](../../tools/ordnance_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
