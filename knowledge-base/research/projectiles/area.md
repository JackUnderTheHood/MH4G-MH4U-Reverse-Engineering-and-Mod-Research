# Which hunter is in this area?

A number between zero and three can describe a room, a position in an array or a member of the session. The usual early quest examples can make all three look the same. Start by arranging for them to disagree.

## From a quest to the session

J12-13945 takes the quest manager in R0. It checks the override at session +0xD72 first. With the marker set, the byte at +0xD74 wins even when the controlled member would skip selection. Without the override a missing member returns zero.

The member's first relative word locates a directory. Its byte at +0x24 supplies the stage. The selector also reads a signed mode at **member** +0x8C. The test holds quest 555 while changing the stage, mode and a [hunter skill](../hunters/body-and-skills.md). For each stage the program has three pointers to lists of weight and area byte pairs. A signed weight of −1 ends the list. Keep repeated area codes when expanding the weights.

| Controlled mode | Observation with ordinary quest 555 |
| --- | --- |
| 0 | Zero without a draw |
| 1 | Use the first list, or the second with skill 26. The introduction check excludes stages 17 through 19 in the empty flag bank |
| 2 | Use the third list when present |

For a nonempty choice the new seed modulo the sum of weights lands in one interval. A null list returns zero. J12-01494 checks introduction classes, including a call to J12-01493. The probe also flips the separate progression bits used by quests 2607, 2619 and 1009 on stage six. The resulting area changes from one to zero. Keep the flag bank separate from the area marker at manager +0xD52B in JPN or +0xDD33 in the Western versions.

The caller slice starts at JPN `0x00685684`, USA `0x0069C360` or EUR `0x0069C394`. It stores stage and area at manager +0xAD1A and +0xAD1B, then writes two zero-extended words at session +0xC8C and +0xC90. Replaying the 13 instructions with their callees across 138 cases per region establishes this one path inside J12-13751. A transition can change the area later.

## Separate four different observations

| Question | Read |
| --- | --- |
| Which actor occupies position i? | J12-19110 checks the index and reads hunter manager +0xA98 + 4 × i |
| Which hunter is local? | In session mode zero J12-19091 scans up to the count at +0xAA8 and calls J12-24319. Hunter body +0x33 must match the signed session index at +0x2F |
| Is the shell here? | J12-17051 compares carrier +0x130 with the session area word |
| Is the monster here? | J12-16506 compares state +0x14C with the same word |

The selection mode here is at session +0x2B. Mode two follows a separate table. The earlier [camera study](../qol/05-quest-ui-target-rewards.md) also used the area at +0xC90. The display project's older shooter label is withdrawn for this path.

In the control the member index is two. Move the actor through all four roster positions and set the area to eleven. The same actor passes local lookup and its [new carrier](carriers.md) passes the area test each time. Now change only the full area word. The shell and monster both fail the comparison. A separate 16-case sweep changes membership while keeping the roster position fixed.

See PJF001–019 and [siege_probes.py](../../tools/siege_probes.py). For the effect on published packages read the [Great Desert controls](fallback.md).
