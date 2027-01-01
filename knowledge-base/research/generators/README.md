# Effect generators and request routing

Identify the generator class, then check selection and the transform it uses. Revisit the failure cases if a request succeeds without the expected emission.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Finding the right generator class](classes.md) | `GNF030` Construct the generator base | 77 |
| [How a request becomes a generator list](selection.md) | `GNF001` Filter an effect list and construct its generators | 9 |
| [Why five generators can share four transforms](transforms.md) | `GNF010` Select a bounded slice of scratch storage | 20 |
| [Reading a generator failure at the right boundary](failures.md) | `GNF110` Count and chain diverge on initializer failure | 2 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/generators.tsv) · [field widths and region offsets](../../fields/generators-values.tsv)

[Offline checks](../../tools/README.md) · [`generator_probes.py`](../../tools/generator_probes.py) · [`owner_probes.py`](../../tools/owner_probes.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
