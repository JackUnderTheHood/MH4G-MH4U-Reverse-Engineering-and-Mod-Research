# Part countdowns, thresholds and the extra ledgers

A [body record](body-setup.md) can point to zone three and part zero at the same time. Follow the selector at +8 to the part slot. The actor keeps **eight six-byte records** at state +0x42E. Each starts with two count bytes followed by two signed halfwords.

| Within a live record | Initialization | Tested later use |
| --- | --- | --- |
| +0 | Zero | Primary count, also used by the family 001 zone switch |
| +1 | Zero | Secondary count |
| +2 | Scaled ordinary row +0 | Primary countdown |
| +4 | Scaled selected row +6 | Secondary countdown |

The tune table is at ETD +0x14. It holds eight ten-byte rows. J12-16194 returns **row plus two**. The signed threshold at its +4 therefore comes from row +6. In contrast, the first countdown in J12-16203 uses the ordinary tuning source. The override test sets different initial values and checks both. The scale comes from float +12 of a 32-byte multiplier row selected by state +0x416.

## Primary threshold

For a direct contribution of 50 to the tested slot, countdowns 49 and 50 cross. A countdown of 51 leaves one. With a base of 201 and scale 1.5, the crossing reloads 301 and sets the corresponding bit at state +0x428. The controlled primary count rises up to 14. Quest mask 0x800 suppresses the increment but still permits a reload. The flag word is at +0xAD60 in JPN and +0xAD64 in USA and EUR. A conflicting adjacent word checks that distinction.

The per-slot bit at +0x41D can spare the countdown. With the tested modifier at +0x7E71 the decrement becomes 66. All three cases still remove 50 HP. The response path also tests group and action, scene, room and selector. Six effective EMD members hold twelve exception triples at the list reached through +0x40. Exact matches suppress the tested gate unless the caller sets the bypass. Never use the primary count alone as evidence that a visible part broke.

## Secondary threshold

J12-16131 compares a signed selector with an optional pair reached through ETD +0x18. Match zero or one selects the bank at state +0x4C4 or +0x4D4. A miss returns −1. Of 110 paired tune blocks, 59 carry this pair. The ordinary bank at +0x4B4 remains separate.

At part row +2 a nonzero limit occurs in 84 of 880 ordinary rows. The two signed bytes at +4 and +5 specify requirements in the test. Write −1 for an unused requirement in a synthetic control. For required selectors 126 and 127, inputs 11 and 17 take the larger contribution, 17. Inputs 0 and 17 do not advance the two-required case. Seeding only these extra banks can move the countdown with **no HP stores**. One control leaves the countdown at one when the ordinary hit is missing.

Now use the actual contact, with 50 in both selected paths. For remaining values of 49 and 50, the controlled secondary count increments, the countdown reaches zero and the requested reaction code at +0x426 becomes 14. At 51 the countdown ends at one. This distinction matters when comparing a displayed hit with an effect or reaction.

See IMF150–173, [setup tests](../../tools/setup_probes.py), [ledger controls](../../tools/hitzone_probes.py) and [settlement tests](../../tools/resolver_probes.py). The [member check](../../tools/enemy_damage.py) verifies every default slot reload per title with an injected unit of 50 and a separate scale of 1.5.
