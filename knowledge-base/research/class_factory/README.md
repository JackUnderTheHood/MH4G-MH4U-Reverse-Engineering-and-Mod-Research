# From a type table to its first allocation

Compare refusal with the first attempted write. Keep the root, tagged and null routes separate and look up each exact entry.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [From a registered type to an allocation request](request.md) | `OCF001` Enter the observed type table at offset eight | 2 |
| [What the allocation controls prove](controls.md) | `OCF003` Contrast refusal with the first attempted write | 2 |
| [Reading a factory binding](methods.md) | `OCF007` Only exact entries receive functional labels | 764 |
| [Boundaries of a class match](exceptions.md) | `OCF005` Separate the root from the tagged route | 2 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/class_factory.tsv)

[Offline checks](../../tools/README.md) · [`class_runtime.py`](../../tools/class_runtime.py) · [`class_directory.py`](../../tools/class_directory.py) · [`resource_types.py`](../../tools/resource_types.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
