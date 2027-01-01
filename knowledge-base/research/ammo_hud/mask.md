# How the panel obtains a two-word eligibility mask

WSF006 tests a supplied mask against inventory IDs. NHF011 follows the producer. The body kind, the equipped record tag and the call mode are three different inputs.

- Kind 10 combines the equipment value with supplemental keys 140–146. Their bit positions are 2, 3, 4, 1, 5, 7 and 8.
- Kinds 4, 5, 6 and 15 in mode 1 visit five signed item selectors. A value of −1 skips the slot. Other tested indices contribute one bit each. Repeated selections still give a single bit.
- In the other mode tested, the four kinds above combine the base pair with the grouped hunter selectors. Of those four, only kind 15 keeps bits 35–37.
- Kind 3 returns zero in the controls.

For the grouped path, selector 129 adds bits 0–2. Pairs (130, 131), (132, 133), (134, 135) and (136, 137) begin at bits 3, 6, 9 and 12. In each pair the lower key contributes three bits and the higher contributes the first bit only. When both are present the narrower one wins. Selectors 138 and 139 add bit 20 and bit 38. The independent checks cover every combination of the four competing pairs, with the first, last and first out-of-range position checked separately.

The ordinary equipment route reads the mask at record `+0x20`. The alternate path selects a different array. Tags 11 and 12 use the high byte of the value at equipment `+0x0E`. Tag 16 uses the low byte at `+0x0C` and returns a single word. The branch choice is supplied to the replay. Use [equipment identification](../layouts/README.md) for independent classifier evidence. The tests derive the selected values from their own program image.
