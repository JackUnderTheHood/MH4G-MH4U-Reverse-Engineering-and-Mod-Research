# Movement before terrain contact

Trace the two clocks, hold timers, displacement sampling and yaw repair. Use the same step sequence in each comparison.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [A movement tick before terrain contact](tick.md) | `MRF001` Update the movement root before terrain contact | 21 |
| [What a motion request can change before it succeeds](transition.md) | `MRF005` Submit a motion to a selected actor layer | 9 |
| [From layer samples to moving the root](sample.md) | `MRF010` Combine root translations and rotations from motion layers | 10 |
| [Root reset, turn words and yaw repair](turns.md) | `MRF011` Turn three actor direction words into Euler input | 7 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/root_motion.tsv) · [field widths and region offsets](../../fields/root_motion-values.tsv)

[Offline checks](../../tools/README.md) · [`root_motion_probes.py`](../../tools/root_motion_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
