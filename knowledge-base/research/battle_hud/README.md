# The battle HUD and party rows

Check where the frame returns, who owns each of the four rows and when a timer or visibility request can change.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Where Q17 returns to the battle HUD](frame.md) | `BHF001` Route the battle HUD frame, party rows and timed groups | 15 |
| [Which actor owns a party row](roster.md) | `BHF005` Pack four HUD rows with local hunter and owned companions first | 8 |
| [Why an amount can stall, disappear or exceed one](limits.md) | `BHF010` Choose seven or ten from auxiliary key 58 | 9 |
| [What changes when the HUD toggles a group](groups.md) | `BHF011` Update a HUD group header and its typed member list | 9 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/battle_hud.tsv) · [field widths and region offsets](../../fields/battle_hud-values.tsv)

[Offline checks](../../tools/README.md) · [`battle_hud_probes.py`](../../tools/battle_hud_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
