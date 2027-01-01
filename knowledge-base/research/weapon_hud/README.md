# Wystones, weapon slots and numeric text

Distinguish an active inventory row, a permitted weapon layer and the value that reaches the text request.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [What the two Wystone slots actually change](stones.md) | `WSF001` Update Wystone nodes and dispatch the weapon HUD | 16 |
| [Two separate gates before the weapon number](eligibility.md) | `WSF005` Check action class four and seven HUD action codes | 6 |
| [What the 21 entries at the old digit candidate do](rows.md) | `WSF009` Compose up to 21 weapon slots and choose a secondary number mode | 10 |
| [A signed decimal in the weapon panel](numbers.md) | `WSF011` Format a gated weapon value as a two-digit minimum decimal | 8 |
| [From the short decimal buffer to a text request](strings.md) | `WSF012` Format into the short buffer following a length word | 8 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/weapon_hud.tsv) · [field widths and region offsets](../../fields/weapon_hud-values.tsv)

[Offline checks](../../tools/README.md) · [`weapon_hud_probes.py`](../../tools/weapon_hud_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
