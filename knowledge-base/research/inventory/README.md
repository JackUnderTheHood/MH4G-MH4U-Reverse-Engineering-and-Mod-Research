# Item eligibility and consumption

Start with the item and its container. Follow an eligible request to the actual count change and check the saved pouch independently.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which item can the player use?](gates.md) | `IVF001` Test a carried-item ID | 22 |
| [Actor pouch and saved pouch](bags.md) | `IVF012` Find the first item in a bounded row array | 15 |
| [Full bags and item requests](requests.md) | `IVF025` Route an item grant and stage an overflow choice | 15 |
| [From item commitment to HP, stamina and a result request](settlement.md) | `IVF017` Settle the committed item and dispatch its effects | 22 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/inventory.tsv) · [field widths and region offsets](../../fields/inventory-values.tsv)

[Offline checks](../../tools/README.md) · [`inventory_probes.py`](../../tools/inventory_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
