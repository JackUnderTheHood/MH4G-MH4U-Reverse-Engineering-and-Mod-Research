# Candidate scores and target choice

Follow an input to its consumer before assigning a weight. Check distance, saturation, ties and the final selection independently.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Follow a candidate into the target vector](descriptors.md) | `SCF042` Prepare selector-specific outputs and normalize a target | 13 |
| [Read the tuning data behind a monster's choices](tuning.md) | `SCF055` Threshold pair reference | 15 |
| [How the six detection counters change](distance.md) | `SCF001` Measure distance to each available hunter | 23 |
| [One received amount, several different scores](accumulation.md) | `SCF024` Add to a peer score | 14 |
| [When a monster takes the largest score](choice.md) | `SCF038` Choose a target by class, score or squared distance | 4 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/scores.tsv) · [field widths and region offsets](../../fields/scores-values.tsv)

[Offline checks](../../tools/README.md) · [`scoring_probes.py`](../../tools/scoring_probes.py) · [`descriptor_probes.py`](../../tools/descriptor_probes.py) · [`enemy_parameters.py`](../../tools/enemy_parameters.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
