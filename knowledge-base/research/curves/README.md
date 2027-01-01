# Motion cursor, compressed keys and equipment nodes

Check the interval before decoding a rotation or remapping a node. The final cursor word and the key pointer have different roles.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Choose the right motion cursor](cursors.md) | `MOF001` Initialize the four-word motion cursor | 18 |
| [Motion key widths, duration and value](packing.md) | `MOF005` Evaluate a code 7 rotation interval | 6 |
| [From an equipment track to its node](equipment.md) | `MOF011` Apply motion tracks through a selected equipment node map | 10 |
| [Every effective LMT motion descriptor](population.md) | `MOF035` Transform codec | 11 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/curves.tsv) · [field widths and region offsets](../../fields/curves-values.tsv)

[Offline checks](../../tools/README.md) · [`curves_probes.py`](../../tools/curves_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py) · [`motion_curves.py`](../../tools/motion_curves.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
