# Where the value lands

Use the live node kind. Input file tags and runtime kinds differ. The two leaf writers receive a pointer 16 bytes into a payload. All offsets below refer to the **full** payload. An ordinary text node redirects group updates to the next linked header.

| Channel | Ordinary or extended leaf | Group or text partner |
| --- | --- | --- |
| 0–2 | Three words from `+0x10` | Three from `+0x00` |
| 3–4 | Size pair at `+0x20` | No property |
| 5–6 | Factors at `+0x28` | Basis pair at `+0x10` |
| 7–10 | Four words from `+0x30` | No property |
| 11 | Phase at `+0x50` | Phase at `+0x1C` |
| 12 | Clamp to 0 through 2 at `+0x54` | Same clamp at `+0x20` |
| 13 | Bit seven at `+0x58` | Bit zero at `+0x24` |
| 14 | Broadcast four packed words from `+0x40` | One word at `+0x18` |
| 15–18 | One of those four | No property |

On extended leaves, selectors 19 through 22 address four words from `+0x60`. The next two select packed words at `+0x70` and `+0x74`. Selector 25 writes one converted byte at `+0x78`. Independent nonzero neighbors make accidental full-word stores detectable. Selectors 26 and 27 take a separate dispatch path to the first two words after the leading word and also mark the owner.

For groups, channel 26 is an example of a successful pending request with no property write. See [the measured cases](population.md). A pending stamp does not establish that any pixels changed.
