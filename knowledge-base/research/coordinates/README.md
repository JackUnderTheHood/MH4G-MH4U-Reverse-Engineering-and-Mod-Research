# Model effect coordinates, clocks and key intervals

Find the actual model row and the clock it uses. Check both coordinate buffers before interpreting a rendered difference.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Locate the model coordinate source](control.md) | `UCF001` Prepare primary and optional model coordinates | 14 |
| [Compare both sides of the particle](banks.md) | `UCF020` Destination buffer | 15 |
| [Keys, samples and closing intervals](polynomial.md) | `UCF008` Evaluate a scalar effect key at the requested time | 18 |
| [Effective EFL model descriptors](descriptors.md) | `UCF048` Horizontal base and range | 12 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/coordinates.tsv) · [field widths and region offsets](../../fields/coordinates-values.tsv)

[Offline checks](../../tools/README.md) · [`coordinates_probes.py`](../../tools/coordinates_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`effect_coordinates.py`](../../tools/effect_coordinates.py) · [`effect_lists.py`](../../tools/effect_lists.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
