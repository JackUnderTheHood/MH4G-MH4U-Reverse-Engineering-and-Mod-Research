# Input snapshots and delayed buttons

Separate held buttons from new edges and delayed chords. Check the active command cache and the regional veto before attributing an action.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [From controller input to a command](snapshot.md) | `KDF001` Refresh or reuse the player input snapshot | 16 |
| [When A and B resolve](pairs.md) | `KDF004` Decode player input flags | 9 |
| [Where the request goes after decoding](commands.md) | `KDF007` Read one cached command bit | 16 |
| [Roll direction, raw sectors and fresh edges](directions.md) | `KDF011` Set a roll request and choose one oriented direction | 7 |
| [What can discard a snapshot](policy.md) | `KDF016` Choose an input restriction from quest state | 12 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/buttons.tsv) · [field widths and region offsets](../../fields/buttons-values.tsv)

[Offline checks](../../tools/README.md) · [`buttons_probes.py`](../../tools/buttons_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
