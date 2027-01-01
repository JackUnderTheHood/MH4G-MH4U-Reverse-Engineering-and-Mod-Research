# Does the proposed step leave the ground?

Start with J12-19668. Work byte `+0x7F0` equal to one returns true immediately. Otherwise body `+0x478 & 0x40000` or a nonzero work byte `+0x9A8` returns false. The remaining route asks J12-19695 to compare the floor with the current Y coordinate minus 60. The Q15 walking caller interprets a true result as a reason to evaluate a drop.

## What the probe holds fixed

A nonzero work byte at `+0x6A8` reuses the height at `+0x6A4`. With an empty cache, the native code translates the current point and a second point at body `+0x6E8` by the same yaw-rotated offset. At zero yaw the offset is (0, 300, 60). The test checks both points at each quarter turn. A controlled hit returns the height and sets a flag through the supplied pointer. An ordinary miss leaves the cache empty.

At Y = 200, a cached or returned height of 139 passes the relative drop test. Values 140 and 141 fail. Do not pass an absolute height in R1 by analogy. With R1 nonzero the alternative path tests whether that unsigned argument is greater than 140 after obtaining a sample.

Q15 clears the cache before rechecking a possible short step-off. It requires a valid sample and depth strictly greater than 60 and no greater than 180. That extra upper bound belongs to the mod. A rejected proposed step can restore both the position and the previous cache.

## Two separate collision masks

J12-03692 combines caller bits with results from J12-19727 and J12-19775, then calls the spatial service. The first adds area membership, mode two and local ownership. The second starts at two and adds actor-specific conditions, including body bit three contributing bit eleven. J12-24337 accepts class six codes 9, 35, 74, 75, 76, 79, 83, 84 and 85, plus class zero codes 120 and 121. The caller excludes those two class-zero cases from bit 13. J12-24349 has two optional gates that are disabled on this route.

The test substitutes the final spatial service. It checks input vectors, masks, threshold edges, cache reuse and control flow. Map collision, the actual landing position and the screen result remain outside the test. See MVF018–024 and MVF049–058 in [the findings](findings.tsv).
