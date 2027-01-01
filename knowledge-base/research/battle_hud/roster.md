# Which actor owns a party row

Begin at BHF005. The row array starts at BattleHud `+0x27F`. Empty is `0xFF`. A companion has bit four set and the low nibble gives its slot. A hunter stores the slot read from its body. A display row is a position in this short list.

With hunters 0 through 3 active, the local hunter 1 and companions owned by 1 and 0, the four bytes are `01 10 00 11`. Before calling the row service, the updater checks the actor again. Record these identifiers separately.

| Physical row | Member | Request |
| ---: | --- | --- |
| 0 | Local hunter 1 | Hunter 1, row 0 |
| 1 | Companion slot 0 | Companion 0, row 1, slot 0 |
| 2 | Hunter 0 | Hunter 0, row 2 |
| 3 | Companion slot 1 | Companion 1, row 3, slot 1 |

The later hunter loop skips the signed session index. The fixture keeps that index, the local eligibility result and each body slot consistent. The test does not define behavior for a corrupt manager. Both companions can match one owner. Either can be inactive or missing. Without an eligible, active local hunter, the reset leaves four gaps even with other hunters present.

BHF006 counts active hunters and companions after reading the tags. Its two passes enable a prefix of the layout bank. The subsequent dispatch reads each physical row again. The comparison covers 2,048 combinations of local index, availability and owner pairs, plus missing pointers and disabled manager controls. See [companion ownership](../companions/slots.md) for changes during removal.
