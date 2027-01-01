# A quantity lookup has two possible owners

TLF006 is the read performed after the award path has recognized a carried-object ID. Its inputs are a system context, actor and item ID. A missing actor, ID zero or an ID above `0x790` returns zero before a roster or save lookup. The actor argument gates the request. The row base comes from a later lookup.

| System byte at `+0x2B` | First row | Row count |
| --- | --- | --- |
| 2 | Saved character `+0xCAF4` | 32 |
| 0, 1 or 5 in the sample | Local body `+0x236` | 40 |

For the saved branch the manager selects a character at `+0x58` in Japan and `+0x5C` in the West. TLF007 adds `0xCAF4` to that character pointer. Adding the manager displacement a second time is an error. For the other branch follow RWF008 to the first local actor and resolve its body at `+0xE30`.

The search advances by four bytes per row. The first matching unsigned key returns its signed quantity from the second halfword. A zero or negative quantity hides a later positive duplicate. Compare positions 31 and 32, then 39 and 40, using different counts in each bank. The last pair distinguishes the 40 active rows from the broader inventory used during [initialization](../wystone_init/setup.md).

This is a first-match read. A count of zero can mean a missing owner, a missing row or a zero count in the first matching row. Collect the owner and row position before drawing a conclusion about [award feedback](award.md).
