# A successful coordinate lookup can still produce zero

J12-16328 can return one after finding a default pair even if J12-13505 cannot find that room in the placement list. Check the room and slot **before** using the output. Filtering out the origin after the call would also discard a legitimate zero vector.

## Resolve the file references

These offsets belong to a decompressed EMD member. The tested parameter pointer starts eight bytes into that member. Use [the placement reader](../../tools/placement_members.py) to validate file references before relocating selected cells in private guest memory.

| File location | Meaning in the measured path |
| --- | --- |
| Header +0x48 | Pointer to eight-byte scene entries. Each scene points to sixteen-byte room entries. |
| Room +0, +1, +4 | Room number, number of vectors and reference to the vector array |
| Vector | Three floats with a stride of twelve. The caller provides sixteen destination bytes. |
| Header +0x4C | Optional group. Follow its +8 reference to scene entries. |
| Default entry | Two bytes, slot then room. A room byte of 255 ends this list. |

The scene and room lists use 255 in their initial byte as the terminator. Confirm the slot is below the room count. Across 110 measured members, 95 have the position group, 86 have both groups and 15 have neither.

## Native calls

J12-16188 accepts the actor, a packed value and an output pointer. It obtains the species record and transfers control to J12-13505. The room occupies bits eight through fifteen and the slot the low byte. A valid lookup copies three coordinates and writes zero in the fourth word. A missing scene or room in the controls clears all four words. The wrapper and another routine share the initial instructions. The tail destination and calls with known coordinates distinguish them.

J12-13772 normally passes through the room. Scene thirteen uses a different table. Its mapping origin is quest manager +0xD9C4 in Japan and +0xE1CC in the Western releases. Room zero bypasses it. The first nonzero room uses the mapping. A separate condition can send intermediate rooms to nine. Room six also maps to nine in the controls. Do not extend this limited test to arbitrary indices.

## What the inventory exposed

The [per-member totals](../../formats/placement-vectors.tsv) cover 393 scene entries, 1734 room entries and 14894 coordinate slots per region. All indexed calls returned the expected data. Of 922 defaults, 896 have a vector. In parameter keys 20 and 90 there are four missing rooms each. Keys 25 and 94 have nine each. The 26 unmatched pairs select slot zero. The default routine returns success and the indexed read supplies four zero words. A controlled mode-seven packet then replaces a nonzero position with the zero vector.

None of the surveyed numbered quest rows uses mode seven. This is a counterexample for a tool that trusts the return code. Ordinary play would additionally need a live request for one of these exact pairs. See PXF041 through PXF052.

## Recheck

Run the retained summary without private inputs. Supply both inputs to repeat 239340 calls across the three programs. These counts include the [quest packets](lists.md) and each default checked in a second mode-seven consumer call. They exclude the smaller synthetic entry suite.

```text
python -B knowledge-base/tools/placement_members.py
python -B knowledge-base/tools/placement_members.py --config CONFIG --titles TITLES
```
