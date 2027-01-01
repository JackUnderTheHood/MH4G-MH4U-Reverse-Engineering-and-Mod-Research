# Test one monster contact

Work from the [current event and target](roster.md). To reproduce a contact, observe the call into the resolver. A nonzero return from the outer test alone is ambiguous. With the monster's list pointer cleared, the fixture sees a nonzero state pointer and no resolver call.

## Follow the indices

* Event +0x1C and monster state +0x518 hold starting slots. The event shape reader J12-21196 accepts indices below 64. J12-21197 accepts body indices below 256. Both use unsigned bounds. Each reads the tag even if the population counter is zero.
* Both banks have a 32-byte stride. Read a byte tag at +0, a float radius at +4 and a triple at +8. Tags two and three also use a triple at +0x14. The [transform study](transforms.md) shows the temporary representation and a case where an excluded shape still consumes a slot.
* Follow the body list through state +0x574. Its **definitions** advance by 44 bytes. Check the first signed halfword for −1 and apply the [mask tests](filtering.md). Use this list and the event geometry list from the same pass.
* With two event shapes and two body shapes, place the first event at zero and both targets at ten and eleven. Place the second event at ten. For unit spheres, the first event misses both. The next test hits the first body. The resolver receives the second event row and the first body row, after exactly three sphere tests.

## Which ordered test runs?

The rows are event tags. The columns are body tags. Each cell gives the J12 index number and the sampled decision at a center separation of exactly **two** on X. Both radii are one. The long shapes run from −2 to +2 on Y. The test supplies a destination for the contact point.

| Event | 1 | 2 | 3 |
| --- | --- | --- | --- |
| 1 | 11111 yes | 11108 yes | 11109 yes |
| 2 | 11106 no | 11101 no | 11102 yes |
| 3 | 11107 yes | 11104 yes | 11105 no |

Each ordered pair runs at distances 0, 0.5, 1, 1.5, 1.999, 2, 2.001 and 4. Apart from the last cell, all pass below two and fail above two. For **3 against 3** only 0.5 and 1 pass in this series. At zero separation the lower test J12-01955 passes with no output pointer and fails when asked for a point. A one-bit overlap test cannot predict the complete call in that case.

For the end controls, move the tag one center along Y while keeping the other shape fixed. Tag three against one, and one against three, both accept three and reject 3.001. One against two still accepts four. Two against one accepts 3.999 and rejects four. These controls support a sphere, a rounded segment and a flatter end in this orientation. Test oblique, degenerate and differently scaled inputs before assigning a universal geometric formula.

## What crosses the boundary?

The successful case passes a pointer to the reported position in R3. The first two stack pointers lead to event and body centers respectively. The next two lead to the **body definition first**, then the **event definition**. The direct shape test and the call into J12-21199 agree on the reported point. The fixture replaces J12-21199 at entry. Contact responses, numerical damage and HP changes require separate evidence.

The 3 against 3 case also needs initialized vector constants and scratch services. In both successful manager calls the allocator receives 6144 and 8192 bytes at alignment 16. Both buffers are returned. A substitute allocator that always returns zero would test a different branch. See CTF004–006, CTF035, CTF040–070 and [geometry_probes.py](../../tools/geometry_probes.py).
