# The two combination rates and the actual roll

[Q10](../qol/03-item-flow.md) has separate display and transaction consumers. Look up RCF010–017 and [the native rows](lookup.md) together. The earlier description of the branch in QF103 left the bit direction unclear.

## Native decisions

- RCF015 dispatches sources 0 and 1 to mode zero, and 2 and 3 to mode one. The two return addresses are distinct. Unsupported sources can still set a completion byte without calling the transaction. The UI path RCF010 can also build arguments without asking for a new rate.
- The query wrapper RCF011 returns minus one for a missing pair. Mode two reads the signed base percentage and clamps it. Modes zero and one require a player. The rate routine checks row flags and effects that can force 100. The remaining path uses the first applicable modifier in the sequence `0xD4` (+45), `0xD5` or `0x115` (+20), `0xD6` (−10), `0xD7` (−20). Two additional queries can add 20 and 10. These labels identify selectors in the tested routines.
- Five inventory checks form a prefix. A miss stops the scan. The bonuses for lengths zero through five are 0, 5, 10, 20, 30 and 50. One path accepts index zero, while the other two require a positive count. The ordinary percentage is clamped to 0–100.
- At the transaction, a **clear** discovery bit sets the working rate to 100. A set bit preserves the supplied value at this branch. The test holds a separate conditional output exception inactive. Success requires the remainder to be strictly below the resulting rate. The two controlled debit paths requested both materials after either result. The tests intercept those requests and never change inventory.
- One effect selects the upper quantity directly. Otherwise a second roll starts from a minimum byte and advances across weights until the remainder falls inside one of them. Eight distinct groups occur in the indexed recipes. One representative per group reproduced all 100 forced remainder values, including the cumulative boundaries. This tests selection, without estimating live randomness.

## Version 1.2.8

The [linked controls](../../tools/recipe_policy.py) use the two hook sites, derive their return paths from the actual callers and compare a 128-byte saved-frame window after each policy. The display policy checks the source in R8. The transaction policy checks the mode in R7 and saved caller at original SP +0x34. Both require the switch, a qualifying source, a rate no greater than 100 as an unsigned value and an aligned candidate pointer.

Each of the six profiles has 892 cases. Across the two callbacks there are 336 in-table tests, 174 aligned out-of-table tests accepted by the current guard, 18 rejected alignment or endpoint tests, 84 display tests and 280 transaction tests. The numeric upper limit covers 255 positions, including 87 beyond the 168 native rows. That condition does not read or validate a recipe. The native list checks produced only valid pointers. No out-of-table event was observed during play in this study.

For a future guard, validate the image, use the native end-exclusive row interval and verify membership independently. Recheck both original consumers with the switch off and on, including the last valid row, the first address of the ingredient index and mismatched callers. The [released implementation](../../../qol/src/q10_combination_success.inc) is preserved for exact rebuilds.
