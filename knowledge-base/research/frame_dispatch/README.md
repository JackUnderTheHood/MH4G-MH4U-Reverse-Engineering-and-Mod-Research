# When the battle HUD receives a frame

Follow the regional admission byte to the Q17 call. Test the two status rotations, companion inputs and bulk hide path.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [What actually reaches Q17?](entry.md) | `HGF001` Dispatch the outer HUD update, group states and roster clocks | 12 |
| [Two concurrent status rotations](cycle.md) | `HGF002` Update two independent rotating status selectors | 13 |
| [The companion has an extra mask source](partner.md) | `HGF005` Form bit zero of the companion indicator group | 5 |
| [Separate the HUD reset from a timed notice](reset.md) | `HGF007` Hide four HUD banks and reset weapon and notice groups | 6 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/frame_dispatch.tsv) · [field widths and region offsets](../../fields/frame_dispatch-values.tsv)

[Offline checks](../../tools/README.md) · [`frame_dispatch_probes.py`](../../tools/frame_dispatch_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`battle_hud_probes.py`](../../tools/battle_hud_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
