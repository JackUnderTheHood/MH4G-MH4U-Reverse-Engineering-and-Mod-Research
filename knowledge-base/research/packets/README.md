# Rendering commands and cache identity

Compare the pointers and occupied words before interpreting a command buffer. A repeated input can leave a payload unchanged or bypass the entire call.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Read cursor positions in words](start.md) | `PPF001` Convert native command state to word positions | 11 |
| [Separate pointer reuse from payload selection](sources.md) | `PPF004` Append a format record unless the same pointer is cached | 24 |
| [Follow one unit through the packet](units.md) | `PPF007` Append seven unit-three segments with eight untouched words | 13 |
| [Which part of the terminal command changed?](tail.md) | `PPF009` Append a short header or a header and one or two payloads | 16 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/packets.tsv) · [field widths and region offsets](../../fields/packets-values.tsv)

[Offline checks](../../tools/README.md) · [`packets_probes.py`](../../tools/packets_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
