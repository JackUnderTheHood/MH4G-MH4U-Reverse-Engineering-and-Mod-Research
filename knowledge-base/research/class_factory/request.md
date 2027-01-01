# From a registered type to an allocation request

Start in the [type directory](../../objects/type-descriptors.tsv). Use the finished descriptor, read its first word and follow the pointer at table offset `+0x08`. Keep this table distinct from the instance virtual table. The register at entry is set to the address of the descriptor.

| Observed route | JPN | USA | EUR | What the test requires |
| --- | ---: | ---: | ---: | --- |
| Tagged allocation | 905 | 942 | 942 | The native selector supplies the heap handle. The allocation dispatch at `+0x24` receives the size, alignment 16 and matching class key. |
| Base allocation | 1 | 1 | 1 | `MtObject` uses heap handle 1 and offset `+0x20` to request four bytes at alignment 16. |
| Direct null result | 45 | 50 | 50 | Two instructions return zero without an allocation request under both test settings. |

For the tagged route, inspect R0 through R3 at the allocator. They hold the heap handle, amount, alignment and type key respectively. A factory may delegate, so `request` can lie outside its entry. Some allocation paths are shared between several classes. Use the descriptor and observed key to distinguish them.

The three aligned cells beginning at the table address were checked in every image. The first points at a return instruction and the second is zero. Their broader purpose is open. The third leads to the tested method. Treat this as a checked prefix.

[Grant and refusal tests](controls.md) · [Regional exceptions](exceptions.md) · [Directory fields](methods.md)
