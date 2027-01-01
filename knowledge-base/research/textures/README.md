# Texture memory, file reads and display surfaces

Trace a file to a measured byte request, installed child and staging queue. Keep the original height, rounded descriptor, effective backing address and displayed output separate.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Match TEX level lengths to the native reader](files.md) | `TXF041` Read a TEX header and request a texture payload | 13 |
| [Count bytes before reading a texture pointer](storage.md) | `TXF001` Set the shared graphics header to one reference | 49 |
| [Follow a memory request through the two candidate pools](heaps.md) | `TXF016` Test whether a free range can hold an aligned request | 12 |
| [Distinguish a mapped pointer from an enqueued transfer](transfers.md) | `TXF022` Partition a staging request into one or more spans | 23 |
| [Check the height used for the allocation](surfaces.md) | `TXF031` Set two child storage pointers and a height adjustment | 35 |
| [A published graphics owner can still be incomplete](system.md) | `TXF038` Prepare default textures and queue six synthetic uploads | 23 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/textures.tsv) · [field widths and region offsets](../../fields/textures-values.tsv)

[Offline checks](../../tools/README.md) · [`textures_probes.py`](../../tools/textures_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`upload_probes.py`](../../tools/upload_probes.py) · [`texture_spans.py`](../../tools/texture_spans.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
