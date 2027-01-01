# How to read a type descriptor

Use a row from the [type directory](../../objects/type-descriptors.tsv). The type descriptor, its dispatch table and the object requested by the factory are three different addresses.

At the registrar, R0 points to the writable descriptor, R1 to the exact type identifier, R2 to the parent descriptor and R3 gives the requested size. The helper returns the descriptor. Its caller then installs a class-specific table. Record both moments. The first table was shared by every observed type in an image.

| Byte offset | Width | Meaning and check |
| --- | ---: | --- |
| +0x00 | 4 | Dispatch table. Use `type_table` after initialization. `return_table` is the earlier shared value. |
| +0x04 | 4 | Pointer to the zero-terminated type identifier. Keep capitalization and nested names. |
| +0x08 | 4 | Next descriptor registered under the same parent. Zero ends the list. |
| +0x0C | 4 | First child. It can already be set when the parent is registered. |
| +0x10 | 4 | Parent descriptor. The null input to the root registration selects a separate fallback cell. |
| +0x14 | 4 | Next descriptor in the same lookup bucket. Zero ends this list too. |
| +0x18 | 4 | Packed allocation size, heap selector and flags. |
| +0x1C | 4 | Type key. The low eight bits select one of 256 bucket heads. |

At the end of the run, group all observed calls independently by parent and by low key byte. For each group, walk the native links in insertion order and require a null terminator. Check every bucket head, including empty buckets. There were 248 occupied buckets in Japan and 251 in each Western build. The largest bucket had nine descriptors. A shared low byte is insufficient for class identity. The links also show why zeroing a partially constructed parent is unsafe. In each image 72 parent registrations returned with an existing child.

## Packed word at +0x18

| Part | Mask | Source in the tested registrar |
| --- | --- | --- |
| Size in bytes | `0x007FFFFF` | Low 23 bits of the requested amount |
| Heap selector | `0x1F800000` | Third stack argument, shifted left 23 |
| High flags | `0xE0000000` | Second stack argument, shifted left 29 |

The first stack argument can supply a key directly. All recorded calls used zero, selecting the name-based route. To check that path with Python, evaluate `(~zlib.crc32(name.encode("ascii"))) & 0x7fffffff`. Do not include the trailing zero. Treat the type ID as metadata. Confirm the full label, parent, table and behavior before assigning a role.

The observed initial selector was zero. High flags ranged from zero through three. A separate test varies all eight flag values against selectors 0, 1, 2, 15, 16, 31, 32 and 63. Each index has a distinct synthetic handle. Sizes change on every call, and the test alternates explicit and computed keys. The selector returned the expected handle in every combination. The meaning of individual high flags remains open.

[Field evidence](findings.tsv) · [Factory tests](../class_factory/request.md)
