# Which equipment value determines sharpness?

The equipment **kind** at the front of a box record and the weapon **kind** at body +0x31 use different numbering. A Charge Blade uses inventory kind 20 in this fixture. The actor selector accepts a separate input. See [inventory identity](../appearance/equipment.md), [the action and gauge study](../qol/04-sharpness.md) and the [guard thresholds](../hunters/guard-and-item.md).

## From the equipped record to two selectors

Read the actor's current body and work pointers. The two sharpness routines pass the **address** of body +0x1C0 as an equipment view. It starts with the kind and a halfword ID at +2. The appearance records use the same leading fields. Copying the entire box structure to this address is outside the evidence.

| ID | Result in the native path |
| --- | --- |
| J12-04235 | Select the compact group by inventory kind. The test covers 1, 6, 7, 11, 20 and 21. |
| J12-04265 | Select a compact definition at table base plus 24 times the ID for kind 20. |
| J12-04288 | Select an armor definition at table base plus 40 times the ID for kind 1. |
| J12-04258 | Test armor byte +6 with 0xC0. On the compact branch test byte +0x16 with 0x80. This second branch extends the older AF039 description. |
| J12-04210 | Return the address of the cumulative endpoint row. The selected index has stride 14. |
| J12-04309 | Return a level. It determines the cap, independently of the row index. |

An ordinary compact definition supplies the index and level at +2 and +3. A relic uses the low byte of the item halfword at +0x0C to select a six-byte record. The low bytes of its first and second halfwords supply index and level. The last halfword remains open. The fixture makes the two paths disagree on purpose. The ordinary choice yields row 7 and level 5. The relic choice yields row 9 and level 3 even when the original selector is 0x8102.

## Initial state and later changes

J12-19366 builds a cap of 150 + 50 × level. It adds 50 if key 0x14 or 1 is present and limits the result to 450. It stores the cap and initial amount at work +0x296 and +0x294, then chooses a tier at +0x293. The armor control gave the fallback amount 150 and tier zero. Two callbacks were intercepted, one reached through the actor method table at +0x114. A write of 255 to work +0x51C falls between them.

J12-19884 takes the actor, signed change and mode in R0 through R2. The [local and weapon gates](../hunters/body-and-skills.md) run before the change. A negative change with mode zero uses these controls.

- Key 0x60 or 0x10E halves losses toward zero with a minimum loss of one. A loss of exactly one first asks a helper with the session and selector 1. Its low bit can cancel the loss. Both outcomes were supplied. The tests establish no random probability.
- Otherwise key 0x61 doubles the loss and narrows it to a signed halfword.
- The tested nonzero mode bypasses those adjustments.

Narrow the sum to a signed halfword and apply the lower bound. A **positive** change reaching or passing the cap sets the full condition even if the old amount already equals the cap. A zero step does not. In a deliberately inconsistent fixture, 460 minus 1 stayed 459 with cap 450.

Both tier loops compare against seven signed halfwords in order. The first endpoint greater than or equal to the amount wins. Tier down requests code 0x27 and a secondary warning. Tier up requests 0x28. A positive full result can then request 0x29. A synthetic last endpoint of 490 with cap 600 allowed 489 plus 2 to reach index 7. The [HUD control](../qol/04-sharpness.md) expects a value below 7. Check the last endpoint and the selected range before indexing a custom palette. No retail item with this malformed combination is asserted.

## Reproduction

Run `python -B knowledge-base/tools/entry_checks.py --config LOCAL-CONFIG`. The [fixtures](../../tools/equipment_probes.py) exercise eight entries 335 times per region. They substitute invented data in the private CPU image, leave instruction text unchanged and intercept the specified calls. The service returns and notification requests do not establish equipment usability, sound or a drawn gauge.

[Entry counts](../../regional/experiments.tsv) · [LYF001–019](findings.tsv) · [Versioned records](versioned-records.md)
