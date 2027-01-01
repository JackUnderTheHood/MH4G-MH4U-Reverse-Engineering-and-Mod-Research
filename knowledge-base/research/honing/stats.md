# Separate the stat request from the honing choice

`J12-04228` takes the stat selector in `r2`. The two bits in the record select the honing mode. They are independent inputs.

| Stat selector | Ordinary weapon | Forced relic route |
| --- | --- | --- |
| 6 | Read attack and add 20 for mode 1 | Resolve the relic row first. The same addition follows. |
| 0 | Read defense and add 60 for mode 2 | Return the relic defense value directly. The addition is bypassed. |
| 18 | Read a signed stat byte | Read the fourth signed halfword with a kind-specific bonus. |
| 19 | Return zero | Outside the tested relic set. |

Mode 3 selects Life and adds neither bonus. The probe uses a non-multiple attack value of 243 to distinguish the truncated fractions on kinds 11 and 12. It also uses a negative byte for selector 18. The ordinary cases use synthetic definitions to separate field choice from particular item values.

For the tested relic paths the row index is four times the high byte of record `+0x0C` plus the low two bits of `+0x0E`. The stride is 12 bytes. The high byte of `+0x0E` chooses kind-specific adjustments. The tests hold the row fixed when changing honing. They cover groups 0–3 and six adjustment values. HNF013–015 document the tested increments.

Forced combinations distinguish branches. They do not establish that an item with those properties can be obtained or honed through normal play. This is an equipment stat lookup. Damage application and the Life event have their own conditions.
