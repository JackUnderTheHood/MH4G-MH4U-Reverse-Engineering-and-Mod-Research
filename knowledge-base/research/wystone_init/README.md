# From quest rows to Wystone cooldown

Separate the shared setup level, two active slots and independent HUD denominators. Check the reset path and the second actor request.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Quest rows and the two Wystone inputs](setup.md) | `WPF001` Clear the actor inventory and initialize body and work defaults | 23 |
| [Two ways the active timer can end](reset.md) | `WPF003` Clear temporary status and convert active Wystones to cooldown | 11 |
| [Which status slots contribute to the mask](status.md) | `WPF008` Rebuild a status mask from 26 of 29 timer slots | 6 |
| [From an item row to the Wystone gauge](display.md) | `WPF009` Read the native Wystone cooldown denominator | 6 |
| [Effect submission and the second request](request.md) | `WPF011` Submit an actor effect and request the associated cue | 14 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/wystone_init.tsv) · [field widths and region offsets](../../fields/wystone_init-values.tsv)

[Offline checks](../../tools/README.md) · [`wystone_init_probes.py`](../../tools/wystone_init_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
