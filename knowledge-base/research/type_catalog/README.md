# From startup slots to type descriptors

Trace each tagged call, the parent and lookup chains, packed allocation fields and the nine size changes.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Where the game starts registering types](startup.md) | `IRF001` Invoke relative startup targets in table order | 5 |
| [How to read a type descriptor](descriptor.md) | `IRF006` Follow parent links including children registered first | 10 |
| [Type registrations that change by region](regional.md) | `IRF016` Separate registered types from archive members | 3 |
| [What a registration entry tells you](groups.md) | `IRF019` Group registrations by actual startup slot | 447 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/type_catalog.tsv) · [field widths and region offsets](../../fields/type_catalog-values.tsv)

[Offline checks](../../tools/README.md) · [`class_runtime.py`](../../tools/class_runtime.py) · [`class_directory.py`](../../tools/class_directory.py) · [`resource_types.py`](../../tools/resource_types.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
