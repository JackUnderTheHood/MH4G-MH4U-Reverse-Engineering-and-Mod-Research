# Element amounts and feedback calls

Read the signed halfword at event +0x48. In the controlled branch the tested bits at +0x40 select one or more terms. When mask 0x208000 is present, the studied route skips this group. The observer also has a later source filter. Check the flags at the actual observation point.

| Component | Flag | Row byte | Mode giving twenty extra |
| --- | --- | --- | --- |
| Fire | 0x10 | +3 | 1 |
| Water | 0x20 | +4 | 2 |
| Ice | 0x200 | +5 | 4 |
| Thunder | 0x40 | +6 | 3 |
| Dragon | 0x80 | +7 | 5 |

**Ice and thunder change order between the row and the mode.** J12-21214 gets the original byte in R2 and a two-word component key on the stack. Mode six at monster state +0x7ACC adds five to a nonzero input. The component-specific modes add twenty only on an exact match. Both additions narrow to a byte. The synthetic wrap cases test the instruction, without assuming stock zones reach those high values.

In the neutral controls, multiply the adjusted byte by the signed magnitude, then multiply by 0.01 in single precision. Add each enabled term in the row order. One case enables all five. A single appearance code in the plugin has a narrower purpose. It cannot stand in for this sum.

## Keep the critical factors separate

J12-19795 takes a hunter and checks the player class byte. For the positive [critical](physical.md) controls with skill 261, the tested element term uses the following factors. The negative and ordinary controls keep the original element term.

| Class codes | Factor |
| --- | ---: |
| 7 | 1.2 |
| 8, 16, 17 | 1.35 |
| 11, 12 | 1.3 |
| Remaining values from 7 through 20 | 1.25 |
| Other bytes | 1 |

J12-19801 tests the event flags too. The sampled eligible classes with mask 0x30007 give 1.15 for class 7, 1.5 for class 16 and 1.2 for the rest. See DF025 for the separate caller gate. Multiplying the main element by this second result would count an unrelated path.

## What else can change?

* J12-19459 can save a victim key, two pointers and a position on the hunter base at actor +0xA29C. The control with an earlier target and bit zero clear at victim state +0x1B4 preserves the old entry.
* J12-21202 uses the emitter direction and a high-byte bias on the ordinary test. With mask 0x10 at +0x36 the supplied points matter. Positive X gives a quarter turn and positive Z gives zero in the cardinal cases.
* J12-21194 can reset two receiver outputs, then use the magnitude byte at +0x65. Categories 34–36 send a value to virtual slot +0xA8. In addition, stage three uses +0xA4 with mask 0x200 and +0xA8 without it. Stage four can send 10.5 to +0xA4 for input seven. These are logged call arguments only.

IMF100–120 link to the [component controls](../../tools/hitzone_probes.py) and [resolver tests](../../tools/resolver_probes.py). Continue to the [integer conversion and HP stores](settlement.md).
