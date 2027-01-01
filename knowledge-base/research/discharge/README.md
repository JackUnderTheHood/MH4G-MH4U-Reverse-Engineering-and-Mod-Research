# What chooses one delayed phial family

Verify the six action modes, saved count and initialized spread. Compare the two request types and their timing with the previous contact sample.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [How the delayed phial family is selected](choice.md) | `DCF001` Set Charge Blade capacity and an initial mode | 20 |
| [From a saved count to a sequence of positions](sequence.md) | `DCF010` Initialize the two delayed phial schedules | 1 |
| [Reading the motion threshold helper](timing.md) | `DCF011` Compare motion positions with thresholds and intervals | 8 |
| [Two contact slots and two feedback bits](contact.md) | `DCF015` Choose a contact value from two active slots | 11 |
| [Discharge effects around the timed request](effects.md) | `DCF018` Choose the initial or attached discharge presentation | 5 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/discharge.tsv) · [field widths and region offsets](../../fields/discharge-values.tsv)

[Offline checks](../../tools/README.md) · [`discharge_probes.py`](../../tools/discharge_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`bursts_probes.py`](../../tools/bursts_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
