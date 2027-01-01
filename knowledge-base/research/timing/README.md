# Service initialization and frame timing

Use the current service pointer and the observed step at the consumer. A configured rate alone cannot establish elapsed game time.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Locate the clock inside the main service](main-service.md) | `TKF001` Initialize the base interface used by the main service | 15 |
| [Which step did the overlay see?](frame-step.md) | `TKF014` Compare the service result with the saved main identifier | 30 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/timing.tsv) · [field widths and region offsets](../../fields/timing-values.tsv)

[Offline checks](../../tools/README.md) · [`main_probes.py`](../../tools/main_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
