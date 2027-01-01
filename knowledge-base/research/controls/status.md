# From action flags to status publication

Use the correct player owner. A field reached through the body pointer at `+0xE30` has a different lifetime and base from the working state reached at `+0xA29C`.

## Pending burst

J12-24321 returns masked bits. Mask bit 31 selects the second word at work `+0xF4` instead of `+0xF0` and then drops out of the mask. For example, asking for `0x80000010` can return `0x10`. The clear operation J12-19399 applies the same rule and leaves the other word unchanged.

J12-22947 first checks ownership. In the local path, provide a controlled result for virtual slot `+0x84`. Only `0x56B` and `0x592` of the tested neighboring codes qualify, with a positive signed body value at `+0x36E` and action bit `0x10`. J12-19505 then ORs two into the pending byte at work `+0x489`. J12-19576 can test the byte and J12-19487 can clear selected bits. The 288 producer cases distinguish a new request from a bit already present. Follow [the contact study](../guard/guard-contact.md) before attributing a burst, recoil or damage to the request.

## Two different Wystone questions

1. Is a slot active? In the local update J12-19453, with unrelated inputs zero, the second status word at `+0x1F8` keeps bits outside `0x0FB00C00`. A strictly positive float at `+0x2C8` or `+0x2CC` sets bit 20 or 21 respectively. Negative and zero timers fail. A foreign owner skipped publication in the control.
2. Is an eligible type active? J12-19799 pairs the published bits with the slot types at `+0x2C0` and `+0x2C2`. Either active slot with type 4 or 5 qualifies. Crossing the active bit of one slot with the type of the other gives a false positive in a naive implementation.

In the first status word, J12-24357 is one source for bit seven. A positive signed value at `+0x224` passes. Otherwise body class 6 also needs an action code from 39, 40, 42–47 or 63. The probe checked codes 0–127 for classes 5–7 and three signed values. The [Q11 timing tests](callbacks.md) exercise a separate duration policy. See CYF007–015 and CYF039–047 in [the evidence](findings.tsv).
