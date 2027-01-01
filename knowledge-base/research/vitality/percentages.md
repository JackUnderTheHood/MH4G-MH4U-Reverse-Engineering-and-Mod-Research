# Two percentages for one enemy

J12-15807 and J12-16303 read the first signed byte of a pair. The latter uses it in a reason-one departure check. J12-16331 and J12-15907 read the second byte for a different reaction. Use the [ETD lookup](../scores/tuning.md) to resolve the current root. On the normal file path its +0x50 is ETD +0x60. This optional reference leads to a signed halfword threshold followed by five two-byte pairs.

| Selection code | Pair index |
| --- | ---: |
| 2 or 3 | 1 |
| 4 | 2 |
| 5 | 3 |
| 6 | 4 |
| Other values tested, including 0, 1, 7 and −1 | 0 |

Of 110 files per title, 34 lack the reference. Of the remaining 76, 62 start with 150, five with 100 and nine with −1. The second check requires positive S+0x7A74 and rejects a signed byte of −1. There are 42 such bytes. Do not infer availability from the second percentage alone. With a missing table the first comparison uses a threshold of zero.

## Select the correct pair

J12-13743 receives a manager. If the quest handle is absent the code is zero. Otherwise it can follow the pointer at handle +0x64 and sign-extend metadata byte +0x8B. If flag bit 16 is set and the quest ID is outside the set tested by J12-13883, it converts a level instead.

| Manager field | JPN | USA and EUR |
| --- | --- | --- |
| Current ID for a negative argument | +0xAD4C | +0xAD50 |
| Flag word | +0xAD60 | +0xAD64 |
| Quest handle | +0xD480 | +0xDC88 |
| Level byte | +0xD9EA | +0xE1F2 |

The [probes](../../tools/vitality_probes.py) set conflicting values in the other layout. J12-13883 also accepts a direct nonnegative argument. The thirteen tested IDs and their neighbors are in the probe. This independently checks the [active ID interpretation](../quests/state.md). Never move all fields by one constant.

J12-13921 stops at the first inclusive bound among 20, 30, 50, 65, 75, 85, 100, 115, 125, 135 and 140. J12-13920 maps those indices to 1, 1, 3, 3, 3, 4, 5, 5, 5, 6 and 6. A level above 140 falls back to index zero. All 256 byte values are checked.

## Preserve single precision

Divide single-precision current HP by single-precision positive maximum HP. Separately multiply the signed percentage by a single-precision 0.01. Round each operation to single precision. The ratio must be at or below the resulting cutoff.

- 20 out of 100 is slightly above the rounded product for 20. The test fails.
- 25 out of 100 matches the product for 25. The test passes.

The [stock sweep](../../tools/enemy_health.py) runs 2,154 boundary calls per title plus 42 disabled-byte controls. Among nominal equalities with maximum 100 and enabled inputs, 159 first comparisons and 177 second comparisons fail. These are counts of table positions. They do not predict how often a hunter sees a reaction.

## Reason one

For a passing first comparison, a current-room destination or positive S+0x79A4 returns one without changing the request. Otherwise mode one can block an attempt when S+0x378 is below S+0x374. Equality permits it. A successful request writes one, reason one and the room, and returns two. See VTF008–019 and the [other reasons](../ecology/decisions.md).
