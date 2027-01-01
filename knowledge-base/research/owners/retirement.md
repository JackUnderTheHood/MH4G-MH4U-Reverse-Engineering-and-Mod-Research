# Retirement, cleanup and reuse

A single retirement request can issue two stop commands. Count the requests at the owner separately from virtual calls on each generator.

1. J12-22233 checks the latch at +0x22C. With a fresh latch and low three state bits of 1 or 2, J12-02682 reads the low nibble of +0x118.
2. Mode 0 calls +0x70 twice on this route. Mode 2 calls +0x7C and then +0x70. Mode 1 returns true from the selector. Modes 3 and 4 take the other owner-state route. The probe records the generator commands and modified words separately.
3. Repeating the request with the latch set skips the selector. A stopped generator can still own particles. See [the earlier lifetime study](../ring/lifecycle.md).

For the composite table, +0x70 points at J12-19149. It walks generator +8 and calls virtual +0x2C with argument one. Slot +0x7C points at J12-19120, which instead sets one flag at +0xC and clears another at +0x3C. Both check a separate nibble at owner +0x204 for an optional resource path.

## Release boundary

J12-19130 releases five generator objects in linked order in the fixture. It next visits the three transform side allocations, returns the member array and clears the inspected counts and links. The test substitutes endpoints and checks their arguments. It does not free game memory. Reacquire the current owner, EFL and members before reading later samples.

The [CPU tests](../../tools/owner_probes.py) separate the stop, the flags, the destructor calls, and the subsequent reset. A visible disappearance still needs a frame and a controlled target. The [presentation study](../ring/presentation.md) tracks those limits.
