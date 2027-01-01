# Which companion actions can change the category

Read the actor's state pointer at `+0xE28` and the separate work pointer at `+0x3C78`. Keep both alive throughout the event. This path can set category 34 at event `+0x3A`.

1. Require work `+0x2FD` equal to eight and code 83 in the eleven bytes starting at `+0x2F2`.
2. Check `J12-16856` with the same option as the caller. With one, state 65, 86, 123, 124 or 125 blocks the change. So does work `+0x50E` equal to one. With zero the test instead uses state 65 or group two with index 31, 32 or 33.
3. Read the group byte at state `+0x2DBC` and index halfword at `+0x2DBE`. Group two accepts 5, 6, 8, 9, 10, 22 and 23. Group three accepts 0, 1 and 26.
4. The qualified path calls the draw service with lane one. A remainder below 50 modulo 100 writes 34. Returns 49 and 149 pass. Returns 50 and 150 fail. The experiment supplies the result. See `ECF001` for the separate [generator analysis](../ecology/decisions.md). The threshold alone cannot establish the frequency of a category in a quest.

The test changes both sides of the group and index checks. A group two index of 287 shares a low byte with 31 and still fails the halfword comparison. Check the resulting event against `IMF114` before attributing later feedback to this path.
