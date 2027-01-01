# Track requests in their own namespaces

A factory selector of `0x1C` identifies a carrier. An attached effect with index `0x1C` belongs to category `0x10`. The number alone is ambiguous.

- `BRF023` attaches index `0x19` at context `+0x6CF0`. Weapon byte one selects two, other tested values select one. An alternate request shifts that choice left two bits and switches the sound from 85 to 86.
- `BRF024` uses the same anchor with index `0x1C` only for signed states three and four. The state gate is narrower than the one-through-four option test at `BRF010`.
- `BRF013` selects a mask for the free emitter. For subtype 4 low words `0x10`, `0x20`, `0x40`, `0x80` and `0x200` with high word zero select 4, 16, 8, 64 and 32. The last request shifts a known result eight bits. An unknown pair uses bit 30 or 31. Subtype 5 uses one or two.

The type 3 child has separate services. A missing sound identifier stops the three tested routes. In mode two subtype `C5` adds cue 240. A cue branch near a burst need not cause it. Compare [the earlier suppression tests](../guard/phial-burst.md).

A group of 255 skips the effect creation call. With an existing handle the follow-up still runs. With no stored handle it does nothing. A real submission that returns zero instead replaces the old handle with zero. Test all three outcomes before treating the absence of a new effect as evidence that the old one stopped. The probe stops at the service boundaries. It does not test sound output, pixels or particle lifetime.
