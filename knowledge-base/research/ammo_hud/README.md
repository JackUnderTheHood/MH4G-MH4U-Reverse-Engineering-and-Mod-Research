# The selected ammo counter and its alternatives

Follow an inventory slot to the count handoff, and compare the symbol, indicators and other text receivers.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Following 35 and 99 through the ammo widget](count.md) | `NHF001` Update a selected ammo row, quantity and indicators | 14 |
| [A visible item can have no decimal quantity](symbols.md) | `NHF005` Read an item palette word through its descriptor | 7 |
| [How the panel obtains a two-word eligibility mask](mask.md) | `NHF007` Read the equipment mask or its alternate selection | 12 |
| [Which indicator does the row enable](gate.md) | `NHF012` Test one stack-selected bit of a register pair | 4 |
| [Two more formatting paths near the weapon control](labels.md) | `NHF015` Format a pair of unsigned message values | 8 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/ammo_hud.tsv) · [field widths and region offsets](../../fields/ammo_hud-values.tsv)

[Offline checks](../../tools/README.md) · [`ammo_hud_probes.py`](../../tools/ammo_hud_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`weapon_hud_probes.py`](../../tools/weapon_hud_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
