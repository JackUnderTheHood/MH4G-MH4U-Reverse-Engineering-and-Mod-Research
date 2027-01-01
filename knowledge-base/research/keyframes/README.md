# Animated transform and color tracks

Identify the clock and the key stride, then follow the active channel through both interval paths. Compare per-byte rounding and the final local pose independently.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which time reaches a transform](clocks.md) | `EKF001` Sample a transform using the selected clock and owner phase | 11 |
| [Intervals and three-axis samples](vectors.md) | `EKF003` Evaluate a seeded three-axis key | 15 |
| [Two distinct fractions in a packed-color track](colors.md) | `EKF012` Blend two packed colors in a key row | 17 |
| [Keyed transforms in ordinary effect lists](files.md) | `EKF044` Scale track offset | 14 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/keyframes.tsv) · [field widths and region offsets](../../fields/keyframes-values.tsv)

[Offline checks](../../tools/README.md) · [`keyframes_probes.py`](../../tools/keyframes_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`coordinates_probes.py`](../../tools/coordinates_probes.py) · [`transform_keys.py`](../../tools/transform_keys.py) · [`effect_lists.py`](../../tools/effect_lists.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
