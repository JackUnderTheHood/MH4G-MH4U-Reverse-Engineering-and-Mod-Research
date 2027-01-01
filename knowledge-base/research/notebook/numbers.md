# Count groups and the order of truncation

Offsets here start at the profile pointer. They already include the data prefix of 0x58 in Japan and 0x5C in both Western builds.

| 128 halfwords per bank | JPN | USA and EUR |
| --- | --- | --- |
| First counter | +0xC5F0 | +0xC5F4 |
| Second counter | +0xC6F0 | +0xC6F4 |
| Start of size pairs, 124 pairs | +0xC7F0 | +0xC7F4 |

Follow the call at `J12-12187` plus `0xA4` to find `J12-21853`. This identifies a short reader that had no paired address in the earlier index. Both Western entries read the second array. `J12-21854` adds both halfwords, takes the low 16 bits and then clamps to 9999. With 65535 and two the result is one.

Two aggregate functions run the individual readers. They share fifteen exceptions with two, three or four members. For example, selector 19 combines 19, 45 and 112 for counts. Its [size reader](sizes.md) uses just 19. The raw second reader returns 32771 for a synthetic halfword of that value. Two such values in a group give six after narrowing. A paired count can already have been capped before the group addition.

With the single-count flag set the page passes the paired aggregate to a formatter and requests a direct string update. With the flag clear the two aggregate results enter [replacement slots](../lexicon/lines.md) zero and one. These names describe the measured inputs. Resolving a gameplay label requires its text and the writer for the same profile.
