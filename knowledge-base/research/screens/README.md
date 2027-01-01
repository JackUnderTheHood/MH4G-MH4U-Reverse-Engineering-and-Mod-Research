# Display settings, buffers and frame submission

Trace a control from its registered entry to the state it actually reads or changes. Record the selected view and buffer before following the frame.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Find a setting by its registration](registration.md) | `SDF001` Build a paired method descriptor | 13 |
| [Know whether the getter reports an edit or the live setting](settings.md) | `SDF110` Read mVSyncEdit | 49 |
| [Read the upper and lower pointers that the CPU actually publishes](buffers.md) | `SDF070` Commit one of two screen records | 14 |
| [Distinguish the queued display pass from the next surface transfers](frames.md) | `SDF050` Route pending presentation and prepare frame transfers | 20 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/screens.tsv) · [field widths and region offsets](../../fields/screens-values.tsv)

[Offline checks](../../tools/README.md) · [`property_probes.py`](../../tools/property_probes.py) · [`stereo_probes.py`](../../tools/stereo_probes.py) · [`seal_probes.py`](../../tools/seal_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
