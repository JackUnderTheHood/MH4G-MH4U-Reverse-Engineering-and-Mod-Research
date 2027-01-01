# Gunlance parent and follow-up objects

Compare three factory selectors and the observed final source. Check parent and child flags, field transfer and request gates.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which object actually handles a Gunlance shell?](dispatch.md) | `ODF001` Construct the type 0x11 Gunlance parent | 11 |
| [Two shell requests with different layouts](requests.md) | `ODF006` Read an item class for the shell continuation | 17 |
| [Follow the parent before the child exists](parent.md) | `ODF012` Build the shell option mask from three predicate families | 21 |
| [A parent can finish without another object](exit.md) | `ODF025` Select the parent exit and optional child | 7 |
| [Child setup, time and repeated contact](child.md) | `ODF017` Prepare the type 0x18 child contact and event options | 19 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/ordnance.tsv) · [field widths and region offsets](../../fields/ordnance-values.tsv)

[Offline checks](../../tools/README.md) · [`ordnance_probes.py`](../../tools/ordnance_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`siege_probes.py`](../../tools/siege_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
