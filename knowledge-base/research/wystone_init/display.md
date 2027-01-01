# From an item row to the Wystone gauge

WPF010 is the item gauge. WSF001 is the separate [weapon panel](../weapon_hud/stones.md). Both read the stone pair. The item gauge also checks the **item ID and level**, chooses a denominator and writes a fractional height. Start at JPN `0x00B88B00`, USA `0x00B9ED30` or EUR `0x00B9ED80`.

For the two four-ID ranges, match type 1 through 4 and require level 1 for `0x04D5` through `0x04D8` or level 2 for `0x0715` through `0x0718`. Item `0x06BD` checks type 5 without this level check. The malformed level zero is a useful control. [Setup](setup.md) writes the higher range for a type 4, but the gauge rejects that level.

| Call input | Meaning on the tested route |
| --- | --- |
| R0 | Layout selector |
| R1, R2 | Companion descriptors |
| R3 | Primary descriptor |
| Incoming stack +0, +4, +8, +12 | Optional complement, item, quantity, actor |
| Local stack `+0x8C` | The same actor at the denominator call after the 128-byte frame is established |

QF118 refers to the hook context at JPN `0x00B88E94`. Do not apply `+0x8C` to the incoming stack at function entry. The two denominator calls read slot `i` in R1. The active getter is J12-19750. Cooldown uses J12-19790. The [duration table](reset.md) gives their values. With a positive active time, that route wins even when cooldown is positive. Otherwise a positive cooldown can seed 25 in the associated [HUD highlight](../battle_hud/limits.md). An already positive highlight keeps its prior value. With no running time, a positive highlight selects the pulse. Without a highlight, zero quantity can enable the empty indicator.

For selectors 0 through 7 use base heights 26, 24, 24, 20, 20, 28, 28 and 26. Let `f` be time divided by its own denominator, and `H` the selected height. Primary height is `2.5 + (H − 2) × f`. Sampling span is `(2 + 22 × f) / 512`. At 1,950 of 3,900 and selector zero these are 14.5 and 13/512. The active complement receives the rest of the height and the remainder of 24 sampling units. The tested fraction 1.5 passes through the arithmetic, including negative remainders.

A deliberate duplicate type-4 pair first draws from half active time, then from full cooldown. Both calls occur and the final primary span is 24/512. This is an input challenge, with no claim that normal play creates this pair. The icon update is controlled here. See IGF020 for an independent icon test. Synthetic backing for the wave table and CPU-side updates cannot establish pulse color or screen pixels.
