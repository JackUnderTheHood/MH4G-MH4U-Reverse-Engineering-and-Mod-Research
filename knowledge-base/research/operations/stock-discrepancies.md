# When the listing differs from the Japanese program

The exact program identified by the Japanese title profile controls native behavior. The instruction listing supplies historical labels and bounds. Both are useful. The complete byte comparison found 10 different rows across nine recorded ranges in 3,379,263 rows. This is a comparison of indexed material. It does not establish complete instruction coverage.

[Each difference](../../functions/stock-differences.tsv) gives the affected range, the original behavior and the listing behavior. Three branch targets agree, but the listing loses the equality test. Three calls to J12-24317 disappear entirely. The other four change arithmetic, an initial value or a predicate. The older findings already used the original program for some replays. The mismatch alone cannot identify who changed a listing or why.

For a replay, verify the stock digest before reading a path. Check any address in this list against the program. Keep the old reference IDs when comparing reports. Use the independent path view for the recovered calls. The one-word entry J12-24317 falls through to the separate indexed start J12-24318. Both are callable. Do not count them as independent selector algorithms.

## OPF028 · Test whether the monster-state scalar at +0x20C is positive

J12-16527 at 0x0093EB04. Follow +0xE28 and compare the float at +0x20C with zero. The original nonpositive case returns zero. The listing instead records one. The map path calls the predicate at 0x00B705F0, 0x00B70614 and 0x00B7062C.

This confirms a predicate without assigning the scalar to health or a particular state timer. Use the stock program for the result.

## OPF029 · Search twenty hunter selector halfwords for a nonzero key

J12-24318 at 0x00CE7830. Reject key zero. Read the body at +0xE30. Ten iterations test two halfwords, starting at +0x2FC and +0x2FE and advancing four bytes per pair. Stop at the first match. The prior landing J12-24317 falls through here and other callers target this start directly.

Three restored calls land four bytes earlier with BE, BF and D9 in hexadecimal. A positive result alone does not prove capture eligibility or a visible marker.

## OPF030 · Restore two conditional exits in related weapon paths

The original branch at 0x00B13858 reaches 0x00B138E4 only on equality. The same distinction applies at 0x00B139E0 for 0x00B13AC4. Both listing records give the right destination but lose the test.

The historical sources do not establish who changed each listing instruction. Verify the flags before using a replay trace.

## OPF031 · Keep the native map gate and initial result

The stock equality branch at 0x00B70704 is conditional. The initial value at 0x00B802AC is zero. Three later selector calls are present in the program and absent from the old graph.

Retain the old graph for provenance. Use path_call and the stock audit for this route.

## OPF032 · Use the original sum for the hunter HP path

The program at 0x00B54360 combines the pre-existing value and adjustment. A different memory read in the listing is unsuitable for replay. The prior recovery evidence independently checked this point.

The sum still precedes downstream handling. It cannot certify the final HP of a monster or hunter.
