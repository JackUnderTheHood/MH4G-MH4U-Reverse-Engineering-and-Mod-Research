# Local monster event records

Identify the selector and separate the outer header from the inner key. Compare the actual part values, target keys, status sources and the local decision to forward a record.

| Read in order | Finding to start with | Records |
| --- | --- | ---: |
| [Which monster state record is prepared](selector.md) | `SGF001` Select a monster event record and gather its state | 10 |
| [The 148-byte actor record](large.md) | `SGF004` Assemble the long monster state event | 27 |
| [The 108-byte actor record](smaller.md) | `SGF008` Assemble the compact monster state event | 34 |
| [Shared record headers and different service gates](headers.md) | `SGF012` Add the four-byte outer header for the position route | 8 |
| [Why a six-byte operation has several callers](spans.md) | `SGF016` Select a zero pattern for the span filler | 5 |

[Findings and limits](findings.tsv) · [source digests](sources.tsv) · [related records](related.tsv) · [methods](../../validation/methods/signals.tsv) · [field widths and region offsets](../../fields/signals-values.tsv)

[Offline checks](../../tools/README.md) · [`signals_probes.py`](../../tools/signals_probes.py) · [`region_fixture.py`](../../tools/region_fixture.py)

[Research catalog](../README.md) · [Game systems](../systems.md) · [Development cases](../../development/README.md)
