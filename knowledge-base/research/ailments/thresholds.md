# Poison and blast buildup

Use the live monster state at actor +0xE28 and the [current tuning data](../impacts/body-setup.md). The effective members contain 102 nonnull poison headers at ETD +0x44 and 109 blast headers at +0x64 per title. These are little-endian file offsets. The ordinary tuning payload begins at file +0x10. Its two loaded links are at +0x34 and +0x54.

| Record field | Poison | Blast |
| --- | --- | --- |
| +0 signed halfword | Starting threshold | Starting threshold |
| +2 and +4 | Decay period and amount | No assumption here |
| +6 | Duration | No assumption here |
| +8 and +10 | Step and upper bound | Step and upper bound |
| +12 | Periodic amount | Contribution at the burst |
| +14 | Period between damage checks | No assumption here |
| +16 | End of checked prefix | Eight [attachment rows](requests.md) |

## How much is needed next?

J12-16466 reads the parameter header in R1, count pointer in R2, threshold pointer in R3 and a scale in S0. A carry pointer and mode arrive on the stack. With a valid row, increment the byte, then cap at 30. Compute a candidate by adding the truncated scaled count-times-step to the base. Compute the upper bound separately by scaling the difference between ceiling and base and adding the base before truncation. Narrow both signed halfwords before taking the smaller value. The [reference calculation](../../tools/status_probes.py) tests small values, negative steps, high halfwords and byte wrap. A count of 255 wraps to zero before the cap. Mode two keeps the tested carry. A missing header retains the previous values.

J12-16325 takes a signed change and tests whether the current status admits it. With the poison target fixed at 113, an eligible 111 + 2 reaches the target and reports success. When poison is already active, the control can still build up to 112. Its next activation is blocked. Other active bits can stop accumulation sooner. See [decay](../vitality/decay.md) for what happens between inputs.

## Watch a start and a clear separately

1. State +0x4E6 can feed a poison change to J12-15999. A successful check reaches J12-16001. Mask 0x02 becomes active at +0x7E80 and clears in the pending byte at +0x7E81.
2. Start resets buildup +0x795C, elapsed +0x7970 and the visual delay +0x791C. It reloads +0x796C and updates the requirement at +0x7968 using a **temporary** count. The actual count at +0x7A70 survives.
3. J12-16000 clears the active bit and the decay and elapsed timers. This time it updates the **stored** count. In the control, the previous buildup and the separate bubble delay survive.
4. A request including mask 0x20 follows an extra cleanup route. In the tested combinations the active byte ends at 0x20, the pending byte at zero. Readiness decides whether a previously active poison completes its count change.

Blast uses +0x4EC, +0x7AB2, +0x7AB0 and +0x7AAE for the pending amount, buildup, goal and count in these tests. The slot at +0x7AB8 routes a burst into [settlement](ticks.md). Neither buildup input means HP has already changed. See AMF001–027.
