# Why five generators can share four transforms

The [earlier GP measurement](../ring/lifecycle.md) saw five generator pointers and four transforms. The ordinary builder J12-19135 provides a way to reproduce that shape. The following numbers are synthetic.

| Accepted generator | Source transform at +0x1A | Compact index at +0x18 | Member displacement |
| --- | --- | --- | --- |
| 0 | 1 | 0 | 0 |
| 1 | 0 | 1 | 304 |
| 2 | 0 | 1 | 304 |
| 3 | 3 | 2 | 608 |
| 4 | 2 | 3 | 912 |

The compact numbers are assigned in first-use order. Source transform 0 is reused. The pointer at generator +0x14 points to that compact member. A separate source **row** index at +0x12 names the generator input in the original observation. Do not confuse the two source indices.

## Allocation and initialization

* The ordinary path requests four scratch bytes per declared transform. J12-12540 supplies a comparison result. J12-19032 checks the byte request against the manager stride, then uses that result as a multiplier. The all-ones result selects one stride before the reference base in word arithmetic. The direct check compares the computed address and never dereferences it. Compaction uses the equal-identifier case.
* Allocate 304 bytes per distinct transform. Append the sum of generator +0x1C byte counts. Virtual +0x1C receives the current tail only for a nonempty slice. A related owner adds 96 bytes plus the J12-05837 lookup for bits 4 through 7 of the EFL options. GNF011 lists all 16 results.
* The high half of EFL +0x78 locates the transform directory. J12-02988 reads the source-relative offset, stores the resulting pointer, records both indices and sets the low options byte. Mask 4 in the source adds mask 2 here. Clearing the low nibble of member +0x110 preserves the other bits.
* The aggregate path instead requests one 304-byte member, takes the EFL +0x8C relative descriptor and clears both indices. A zero offset stays null. It does not request the ordinary scratch map.

The 256 ordinary compactions per program vary four index patterns, two link states, two reservation vectors and all 16 option nibbles. Six further cases exercise missing storage. The [tests](../../tools/generator_probes.py) check placement and the byte immediately after the allocation. Later allocation accounting can change the size at owner +0x1EC.
