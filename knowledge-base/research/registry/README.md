# Descriptor tables, construction and retirement

Check the range before translating a pointer. Follow the descriptor kind, name entry, allocation and actual retirement path before reusing an inline binding.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Test the complete interval before translating](bounds.md) | `DEF001` Translate a nonempty subrange of registered memory | 6 |
| [Which registration entries have a separate lifetime?](manager.md) | `DEF004` Populate the inline renderer registration table | 21 |
| [Retained inputs and derived binding data](states.md) | `DEF008` Initialize the common descriptor reference header | 34 |
| [Three different name and descriptor operations](checks.md) | `DEF018` Create a named group from eight-byte rows | 7 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/registry.tsv) · [field widths and region offsets](../../fields/registry-values.tsv)

[Offline checks](../../tools/README.md) · [`registry_probes.py`](../../tools/registry_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
