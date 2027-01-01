# Projection slots and screen coordinates

Verify the selected camera and constants before comparing projected coordinates. Keep the sampled screen and eye explicit.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which view gets a turn?](slots.md) | `LVF001` Dispatch admitted camera slots in order | 12 |
| [Decode a camera update past the initial matrix](constants.md) | `LVF013` Build the active camera constant blocks and view marker | 12 |
| [Keep projected damage in the camera's coordinate system](coordinates.md) | `LVF025` Transition factor | 20 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/projections.tsv) · [field widths and region offsets](../../fields/projections-values.tsv)

[Offline checks](../../tools/README.md) · [`matrix_probes.py`](../../tools/matrix_probes.py) · [`quad_probes.py`](../../tools/quad_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
