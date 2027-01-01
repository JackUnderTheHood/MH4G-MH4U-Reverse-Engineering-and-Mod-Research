# Great Desert siege ownership in v1.2.8

**Finding.** When the normal local hunter check cannot identify a siege owner, the special Great Desert fallback uses the current area to index the player roster. This can reject a matching owner in a different position. It can also accept an actor without checking the ordinary session membership bytes. The native [area writer and local lookup](area.md) distinguish these values.

This is an offline reproduction of the released policy. No released code or package was changed. The controls deliberately vary values independently. They cannot tell us how often the game reaches this fallback or which combinations occur in a quest.

## Reach the right branch

The full-byte sweeps supply the required event, owner selectors and actor classes. Decimal subtypes give the following results.

| Mode-eight fixture | Accepted subtypes |
| --- | --- |
| Hunter siege, type 22 | 0 and 2 through 11 |
| Stage siege without a hunter | 8 and 9 |
| Hunter barrel child, type 3 | 0, 1, 2, 12 and 16 |

For the siege fixture, the event begins at shell +0x168. The guard also checks the dispatch table, flags `0x2001`, positive signed power, origin, typed ownership and live target. Stage packets have origin two, both owner tags three, selector two and an event owner equal to the shell. A changed ID, mismatched point, missing common read or cleared latch prevents the tested join. Hunter siege subtypes two and eleven can carry a zone of 45 while retaining the orange [fixed style](observer.md).

In the hunter case, the ordinary lookup uses the local reference and hunter type, checks session byte +0x5A against one and compares hunter body +9 with shell +0x130. It excludes 255. The siege branch also compares the owner pointer with that local actor. The fallback runs if the ordinary lookup fails or the owner disagrees.

## Counterexample

Keep a valid owner, matching event and matching shell and hunter areas. Set stage six, the expected victim type and model 46, and enable the fallback. Place the owner in roster position two. Set the area to one. Leave the ordinary local reference absent.

1. The fallback accepts the stage, session mode and area range.
2. It checks the same area on the carrier.
3. It looks at hunter manager +0xA98 + 4 × **one**. The owner is at position **two**. Admission fails.
4. Move the pointer to position one without changing the area. Admission succeeds. With an area of four or above the range check already fails.

Per profile the larger matrix uses seven areas (0, 1, 2, 3, 4, 13, 22), four roster positions and subtypes 0, 2, 3, 4 and 11. With the correct primary reference all 140 pass. With it absent only subtypes two through four are eligible for the fallback. Of those 84 combinations, twelve pass and 72 fail. The six profiles repeat this controlled result.

Set the position equal to the area and vary session +0x2F and hunter body +0x33 independently across all four values. Each route accepts the 48 mismatched combinations. The primary route has a supplied local reference. The alternate route relies on the indexed owner and area. A contradictory carrier area fails both routes.

## What would settle the remaining question?

In an authorized future observation, retain the exact fallback branch, current local pointer, actor and event owner, membership bytes, area and all occupied positions at the same contact. Distinguish an unavailable local reference from a genuinely foreign owner. Until the ownership rule is established, a failed lookup should leave attribution unknown. Do not infer remote-player identity from an area match.

See PJF050–053, [the native launch tests](../../tools/siege_probes.py) and [the linked observer tests](../../tools/damage_policy.py).

## Acceptance checks for a later change

Preserve the 140 normal local-owner cases and the separate stage and barrel paths. Where a trusted independent lookup establishes the owner, moving the same actor to a different roster position must not change the result. In the fallback fixture test a foreign member in the same area, a missing local reference, an old actor address with a replacement body and a mode change while the event is held. Reject an unverified identity even when area and array index happen to match. Keep the original amount, displaced instruction, event ID and one-time consumption. Repeat the suite on each actual linked profile. The historical tests here intentionally retain the v1.2.8 expectations.
