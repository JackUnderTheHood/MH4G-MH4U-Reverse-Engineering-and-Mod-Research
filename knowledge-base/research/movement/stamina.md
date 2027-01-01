# What do 150, 200 and 360 measure?

They are base stamina costs in this path. The same guard score also feeds a reaction classifier. Treating the two outputs as a single recoil distance gave the wrong interpretation in the original GF049.

## Follow the destination

| Stage | Entry | Observation |
| --- | --- | --- |
| Impact | J12-19673 | Reads the starting byte and applies selector adjustments and the independent reduction bit |
| Reaction | J12-19490 | See HSF018 for the separate class lookup at JPN `0x00B0E5B0` |
| Charge | J12-19624 | Selects a negative float with magnitude 150 below 15, 200 at 15–39, 360 from 40 |
| Adjustment | J12-19765 | Rejects a foreign owner. Combines cost selectors and auxiliary keys. Passes a one-shot amount to the writer |
| Store | J12-19526 | Updates body `+0x354` subject to current ownership, quest gate, inhibition, extra reduction and bounds |

Starting at 900 with no modifiers, scores 14, 15, 39 and 40 left 750, 700, 700 and 540. The tests checked execution of the downstream functions, preserved XYZ and rejected any non-stack write outside current stamina. A step multiplier of three exposed accidental continuous scaling. A foreign actor or a blocked cost kept 900. With just 100 available and no inhibition, the charge stopped at zero.

## Modifiers worth preserving

J12-19765 checks selector 201 for rank +2, 202 or 7 for +1, 203 for −1 and 204 for −2. The four auxiliary bytes can raise rank through key 4 and, only with the extra option, key 33. The guard path passes zero for that option. The cost factors for ranks −2, −1, 0, 1 and at least 2 are 1.35, 1.2, 1, 0.75 and 0.5. The common writer can further reduce or veto the charge.

[The probe](../../tools/movement_probes.py) makes 578 calls to the selector per program, including all 256 starting values with the reduction bit off and on, and 96 calls isolating the intermediate adjustment. The two adjacent quest fields carry conflicting controls so a shared regional offset cannot pass. See [the actor tests](../hunters/guard-and-item.md) for reaction classes and [the original guard study](../guard/guard-contact.md) for timing. Neither this charge nor a selected reaction alone establishes visible movement or an HP loss.

The correction record is `prior.MVF001`. See MVF001 and MVF002 in [the findings](findings.tsv).
