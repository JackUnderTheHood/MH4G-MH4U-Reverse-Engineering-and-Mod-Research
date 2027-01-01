# What does one damage number measure?

The ordinary label starts from a positive **contribution**. A later routine can combine several contributions, apply a different HP limit or ask another writer to restore HP. Keep the actor, invocation and stage with every number.

## A complete contact with a short HP bar

The [historical overkill capture](../damage/damage-arithmetic.md) records 62 against 18 remaining HP. IMF138 constructs a separate input with the same arithmetic. Two spheres have radius one. At center distances one and two J12-21208 calls J12-21199. At three it misses. Power 124, a shot zone of 50, no critical and unit factors make the calculation reproducible.

| Boundary | Observation |
| --- | --- |
| Resolver after the latch | The event points back to the victim and body and contains the computed point |
| J12-15955 +0x44 | R4 is 62, R6 is slot zero, R8 is the victim and the old halfword is zero |
| Return from the pair | Contribution is 62 and current HP is still 18 |
| J12-15953 +0x93C | Pass −62 and the maximum HP to J12-16251 |
| Three stores inside J12-16251 | −44, then 0, then 0 |
| Back in the parent | In the ordinary lethal control the reaction halfword at +0x426 becomes one |

The paired contact runs through the stock resolver without substituted calls. The lethal settlement test intercepts the later reaction transfer after checking the stores. The [HP writer study](../vitality/hp-writers.md) also tests nonzero lower bounds. The [display observer](../projectiles/observer.md) runs in a separate guest using the captured inputs.

## Reconstruct the arithmetic at the right point

At J12-21199 +0x1A44, record S17, S26, S16, S20, S19, S25 and S18. In the tested path these supply power, source factor, [physical factor](physical.md), subtype, critical, condition and the [element sum](elements.md). Round each multiplication in order to binary32. Add S18 in binary32. A positive fraction below one becomes one. Otherwise truncate toward zero and keep the signed low half. [damage_math.py](../../tools/damage_math.py) expresses those steps using only the Python standard library.

In the direct controls J12-16038 reads the received factor independently. Its first-use mask at +0x500, gate +0x554, current key and quest input can change the product. An unset mask with the gate enabled exercises factors three, two and one in modes zero through two. Repeating the same mask exercises the later factor. Keys 67 and 68 bypass these extra factors in this sample. If a **positive** amount narrows to a negative halfword after scaling, the minimum can still make it one. A separate mode-two substitution in J12-15955 can replace the addend with 10,000. Never infer an actual 10,000 point hit from that register alone.

At +0x44 in the ledger helper, R5 points to state +0x4B0. R0 equals R5 + 2 × R6. Read the old halfword at R0 +4. The store can wrap. At the same boundary, the first saved word is the event and the saved caller is at +0x14. The resolver stack lies 24 bytes higher. These checks prevent a sample from another caller being attached to the wrong contact.

## Several contributions can become one HP delta

DF051 observed 13, 12, 13, 16 and 13 across two actors. The synthetic control deliberately directs that sequence to **one** actor and alternates slots zero and one. Five event IDs remain available. The eight signed ledger entries begin with 39 and 28. Settlement takes 67 once, leaving 933 from 1,000. Clearing the ready byte or selecting group 14 prevents the tested HP change. J12-16295 clears the entries separately. The [part path](parts.md) can use other amounts at the same time.

## Recheck the outer writer

The family 001 method at virtual offset +0x148 rejects the ordinary lethal path on **quest 821**. The test varies IDs 0, 820, 821 and 822, two families and four starting HP values. For key one and 821 a contribution of 50 on 18 HP writes −32, 0, 0 and then **1**. The last assignment is outside the delta helper. The other family stays at zero in this control.

The actual numbered member for 821 has stage 18, a single large placement with key one, no invasion and 25 small references per phase. The [placement survey](../placements/lists.md) makes this an independently relevant pair. Reaching the pair in gameplay still needs a live encounter. Compare current quest IDs at manager +0xAD4C in JPN and +0xAD50 in USA and EUR. The neighboring test words disagree on purpose.

See IMF130–144, [resolver_probes.py](../../tools/resolver_probes.py) and the [three-region totals](../../formats/enemy-damage.json).
