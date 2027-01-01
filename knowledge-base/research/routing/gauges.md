# Two bounded gauge paths

## First gauge

J12-15925 supplies the ceiling at `+0x51E` to a continuation 32 bytes after the start of J12-16264. Calling J12-16264 directly only tests pair (10,110). A range-only search would merge these jobs.

The update requires bit zero, a clear bit 19 at `+0x1B4` and a parameter at `+0x30`. For the tested changes the first gauge at `+0x520` is bounded below by zero and above by the larger of its old value and the supplied ceiling. A previous 25 with a new limit of 20 stays at 25 on a small positive change. A negative change can still reduce it. Check the mode and response flags separately.

J12-16316 forces mode zero when either owner constraint fails. Zero removes request bit zero. Two adds the bit and initializes `+0x524` from a signed halfword or 7200. With bit 5 of `+0x7904` and the condition gate, add sixty times the child adjustment. Neither operation establishes a unit in seconds.

## HP bands and the second gauge

J12-16128 first checks `+0x539`. With a tuning row, divide current HP by a valid maximum, subtract from one and multiply by ten. Convert to unsigned, use the low byte and cap at nine. The lookup uses ten floats starting at row `+0x10`. The test uses mid-band values, full HP and zero HP so an exact decimal threshold need not equal its binary32 approximation.

Multiply the change, add the small positive bias near 0.0001, truncate and sign-extend the low half. A negative value of -20 with a unit multiplier can become -19. An optional factor after this point has its own truncation. The addition to `+0x528` narrows again before the clamp. The ordinary upper limit is a signed parameter or 600. For raw 48 and 49 a quest service result of at least six lowers a supplied limit by 150.

Reaching the cap can set bit 2 or bit 4 at the halfword `+0x3D8`. A positive hold or a mode guard can suppress the request even at the cap. Consult the separate low bit at `SEF016` before interpreting the wider historical `IF040` observation.

## Recovery

J12-16265 asks for a first-gauge change from a selected row or 500 and clears the mode. For the second gauge, compare with 0.8 times the ordinary threshold or the default threshold of 600. Equality qualifies. The service request then uses 600 as the change. The gauge setter can see an override, so distinguish the ordinary definition from the active parameters when checking the result.
