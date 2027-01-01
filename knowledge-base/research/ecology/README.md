# Departure decisions and ordinary area routes

Check eligibility and elapsed state before looking for a route. A graph edge alone cannot explain a departure.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Trace the time a monster stays in a room](residence.md) | `ECF020` Load room residence parameters | 15 |
| [Distinguish a departure request from an area change](decisions.md) | `ECF001` Step a halfword draw lane | 19 |
| [From an AI operand to the next room](routes.md) | `ECF037` Read the scene room index bound | 10 |
| [Reproduce a room graph](field-graph.md) | `ECF047` Peer rank | 16 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/ecology.tsv) · [field widths and region offsets](../../fields/ecology-values.tsv)

[Offline checks](../../tools/README.md) · [`ecology_probes.py`](../../tools/ecology_probes.py) · [`enemy_routes.py`](../../tools/enemy_routes.py) · [`enemy_parameters.py`](../../tools/enemy_parameters.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
