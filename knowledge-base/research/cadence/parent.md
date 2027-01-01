# The embedded link and the parent class

Treat owner `+0x210` as the beginning of a separate link. The byte at link `+0x0A` is owner `+0x21A`. Initialization can populate it from a parent type lookup. The two entry points then share a decision body.

| Check | Initial call | Later refresh |
| --- | --- | --- |
| Entry | `J12-05032` | `J12-05029` |
| Option byte within the link | `+0x11` | `+0x12` |
| Failed enabled parent-byte gate | Status 3 | Status 2 |
| Final restriction option | `+0x13` | `+0x13` |

The parent classifier returns zero for a missing pointer. It tests fifteen identities in order. The first thirteen successes yield one through 13, followed by 15 and 16. An unmatched **present** parent yields 14. The fixture also checks a match through an ancestor descriptor. These class codes have no inferred actor names.

Class eight checks the parent byte at `+0xFC`. Classes one and 13 use `+0xD2C` in the controls. Without the enabled gate the direct comparison uses the session identifier. A match gives one, a mismatch gives two and 255 can leave zero. The enabled parent path can accept 255 as one. A final restriction can demote one to two.

The separate attachment response helper tests two different nested status words for classes two and three. Bit `0x800000` selects five first. Otherwise the tested order is `0x200` for three, `0x06` for one, `0x1040` for two and `0x08` for four, with zero as the remaining result. These are response codes. Keep them separate from both parent class and link status.
