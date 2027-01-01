# Departure decisions and contribution channels

Compare the exact caller order and early exits. A byte store can leave the old value intact, and a request can survive a rejected response.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which departure check can win?](departure.md) | `DMF001` Route Rath departure checks by scene, family and quest | 14 |
| [Which metadata survives settlement?](reconstruction.md) | `DMF008` Prepare area metadata before monster contribution settlement | 36 |
| [Separate accumulation from HP](channels.md) | `DMF020` Accumulate a part channel or route a special response | 14 |
| [Two timer paths and a surviving request bit](responses.md) | `DMF025` Apply a lower bound to the second response timer | 13 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/decisions.tsv) · [field widths and region offsets](../../fields/decisions-values.tsv)

[Offline checks](../../tools/README.md) · [`decisions_probes.py`](../../tools/decisions_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
