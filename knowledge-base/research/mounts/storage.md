# Admission and storage before the first particle

## Find the first failing check

J12-05532 writes the original row ID, successful ordinal, transform ID and live dependency pointer. J12-02466 checks the low twenty status bits. A failure at this point leaves part of the generator initialized. A later empty chain can be the result of [rollback](../generators/failures.md). The row predicate at owner +0xDC has already run and tests a different word.

On success J12-05801 obtains three more descriptor pointers from the upper 24 bits of the remaining directory words. Preserve zero as a null pointer. The low nibbles feed the packed generator options.

## Calculate effective capacity

Start with the unsigned halfword at shared descriptor +0xC. Mask 4 at shared +8 preserves that count in these checks. Otherwise add the two unsigned halfwords starting at +0x48 and inspect the mode copied from bits 8 through 11 of owner +0x118.

| Mode | Condition on the sum | Effective count |
| --- | --- | --- |
| 0 | Greater than 3 | floor of 5 times the count divided by 16 |
| 1 | Greater than 1 | floor of 9 times the count divided by 16 |
| Other tested cases | Any remaining case | Original count |

The tests cover four modes, two flag states, four capacities and six sums. Rounding can reduce a small count to zero. The mode's wider gameplay meaning remains open.

## Optional member buffers

J12-02984 reads four halfwords at transform descriptor +0x68. The first sets a flag. Either middle halfword requests a single 32-byte slice. The last requests 48 bytes, placed after the first slice when both exist. A null allocation on a nonempty request fails. J12-02983 releases this storage separately from the 304-byte member.

J12-02985 and J12-05531 can choose an initial value from a signed word. For a nonnegative direct value the low half survives. A negative word selects the low twelve bits of a generated value. J12-19034 chooses the manager or a separate state according to its second argument. Identical deterministic fixtures agree across three successive calls. The tests make no claim about real-time timing or probabilities.
