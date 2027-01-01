# Where the two glyph scale factors come from

Follow the same two words through the [initializer](../contacts/README.md), [child allocation](children.md) and [record writer](../drawing/records.md). The static image contains zeros. `J12-24717` writes a pair of zeros followed by a pair of ones. The one pair begins at `0x01036AC0` in Japan and `0x01056098` in both Western builds. The first-child and later-child paths copy it to full leaf `+0x28/+0x2C`. For the record writer that pair is at body `+0x18/+0x1C`.

The [three-program test](../../tools/typeset_probes.py) runs the initializer and then a direct text request, character lookup, linked expansion, paired traversal, binding and CPU record assembly. It uses synthetic fonts and pools, two intercepted support calls for span and texture work, and no real device.

| Pair at allocation | First glyph dimensions | Second glyph dimensions | Style window |
| --- | --- | --- | --- |
| 1 and 1 from initialization | 9 by 20 | 16 by 20 | 400 by 240 |
| 0 and 0 forced afterward | 0 by 0 | 0 by 0 | 400 by 240 |
| 2 and 3 forced afterward | 18 by 60 | 32 by 60 | 400 by 240 |

The first measurement uses a one-character call. The second uses two characters with **no ordinal initialization** in this control. Both children select slot zero. The second write replaces the first and slot one remains untouched. This is an intentional failure case for the synthetic pool. It explains why two processed characters can leave only one useful CPU record.

The controlled change separates a missing initialization step from the earlier [workspace hypothesis](commands.md). It does not establish a final pixel size, the active native owner during gameplay or the behavior of a private producer under load.
