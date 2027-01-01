# The companion has an extra mask source

The actor at HGF002 uses two distinct pointers. Its contact state is at `+0x3C78`. Its body or action state is at `+0xE28`. Do not apply action offsets to the contact state.

**First bit.** HGF005 reads the state byte at contact `+0x4F6`. States 34 to 49 except 45 normally qualify. The optional check rejects body action 35 at `+0x2DBE`. The status rotation passes zero and skips that check. State 45 follows the same fallback as states 33 and 50. On that path an override byte equal to one at contact `+0xB47` qualifies by itself. Otherwise a bit in `0x3400` at contact `+0x7D0` is sufficient.

**Second bit.** HGF006 asks for `0x0200` at `+0x7D0` if the type at `+0x2FE` is zero or one. Type two instead tests for exactly one at `+0x50E`. The sampled type three rejects both alternatives.

The caller packs these replies as bits zero and one. Rows 23 and 24 in the 27-row table read them by index. The hunter path supplies zero for this extra word. Retain the earlier [contact evidence](../palico/gates.md) when interpreting shared flags. The HUD reads cannot by themselves give the full combat meaning of a state.

The test varies all four two-bit combinations independently of the three full words. A different table input can preempt either of these rows. Missing a visible change is insufficient to conclude that the predicate failed.
