# Taking an item from a shared grid

Use the regional cell bank and both masks. Compare room with held quantity, then check whether the local actor actually received the item.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [The 40-cell item selector behind an old number candidate](selection.md) | `IGF001` Handle input and item transfers for a five by eight grid | 11 |
| [Address a cell and check both masks](masks.md) | `IGF005` Address an explicit shared item cell | 11 |
| [Room for an item and quantity already held](quantity.md) | `IGF011` Find remaining space for an item on the grid route | 9 |
| [When selecting a cell changes the pouch](transfer.md) | `IGF016` Start the item transfer animation on a bound track | 4 |
| [Grid handles, coordinates and icon colors](icons.md) | `IGF018` Collect at most forty UI handles in depth-first order | 15 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/item_grid.tsv) · [field widths and region offsets](../../fields/item_grid-values.tsv)

[Offline checks](../../tools/README.md) · [`item_grid_probes.py`](../../tools/item_grid_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`ammo_hud_probes.py`](../../tools/ammo_hud_probes.py) · [`battle_hud_probes.py`](../../tools/battle_hud_probes.py) · [`weapon_hud_probes.py`](../../tools/weapon_hud_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
