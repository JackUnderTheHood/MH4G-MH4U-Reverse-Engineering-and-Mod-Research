# Two separate gates before the weapon number

The action test uses the hunter body class and code, independently of weapon kind. Class 4 with code 27 through 33 passes. The second test obtains a 64-bit mask, then reads up to 46 inventory IDs on a four-byte stride from body `+0x236`. It checks the type at `table + 20 × ID` before looking up a bit. The tested branch never consults the row quantity. An ID with zero adjacent count can therefore still satisfy this predicate.

| ID or range | Bit selected |
| --- | --- |
| 87–106 | 0–19 |
| 107–114 | 21–28 |
| 115 | 20 |
| 116, 117 | 37, 38 |
| 118–121 | 29–32 |
| 122, 123 | 34, 33 |

Within the tested interval 86–134, only IDs 87–123 have type one. The separate mapper also knows several type-four IDs and returns 255 for 125. Its wider domain does not admit those rows into this search. The tests vary all byte IDs for the mapper and distinguish the last slot from slot 46 in the scan.

The mask supplier is a controlled endpoint. A match proves only the behavior given a particular supplied mask. On success the [row producer](rows.md) can choose tint 3. The [numeric layer](numbers.md) checks eligibility again. For a missing number inspect both decisions and the layer membership before looking at glyphs.
