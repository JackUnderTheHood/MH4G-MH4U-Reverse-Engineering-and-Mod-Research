# Monster activation and setup records

Check the activation mode, owner bit, quest code and region. Then follow placement, requested actions, attachment rows, initial levels and reference release separately.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Activation and the starting HP record](activation.md) | `BIF001` Initialize a monster for the selected activation mode | 20 |
| [Placement keys, room rules and action requests](placement.md) | `BIF006` Copy a resolved placement payload | 11 |
| [Secondary action publication and the motion call](motion.md) | `BIF011` Publish the secondary action pair | 20 |
| [Part attachment and the three-slot limit](model.md) | `BIF016` Attach model parts selected by three rule sources | 41 |
| [Starting gauge and optional parameter rows](rows.md) | `BIF025` Load an indexed tuning row into two groups of state words | 28 |
| [Reference replacement and last release](references.md) | `BIF031` Refresh indexed references and retire three cached entries | 9 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/birth.tsv) · [field widths and region offsets](../../fields/birth-values.tsv)

[Offline checks](../../tools/README.md) · [`birth_probes.py`](../../tools/birth_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
