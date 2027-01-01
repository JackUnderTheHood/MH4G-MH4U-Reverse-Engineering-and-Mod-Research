# Check the Life event at its actual boundary

Read the [original native study](../life/native.md) for the hit filters, cooldown and observation history. The stock resolver reads the current weapon from the avatar and tests halfword `+0x12` for selector 3. Only an eligible event reaches the seed transition. The seed is a halfword at event `+0x8A`.

`J12-03557` takes the value in `r1`. Replace zero with one, multiply by 176 to get `p` and return the low 16 bits of `p + 173 × floor(p / 65363)` over this domain. The helper returns a value without modifying the event or shared state. Keep the separate stateful helper LF021 distinct.

`honing_probes.py` calls the regional entry for **every** unsigned 16-bit input. All 65,536 returns per build agree with that arithmetic. Of those inputs, 19,674 give a result below 30 after reduction modulo 100. Reusing each result as the next input yields 17 cycles. The tests count each input once, including zero and one even though they give the same output.

The count is a property of the input domain. It cannot predict the mix of combat seeds, the fraction of hits that satisfy the earlier checks or the number of heals during a hunt. The historical observations in LF023 have their own denominator. To compare an implementation, log the gate, the event seed, the returned halfword, the threshold decision and the cooldown change separately.
