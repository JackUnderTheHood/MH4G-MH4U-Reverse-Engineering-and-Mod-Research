# Separate the HUD reset from a timed notice

A disabled session path goes to HGF007. It walks banks of 23, 5 and 8 optional controls in order. It then handles window indices 0, 3 and 2 using order values 27, 27 and 17. Four group requests carry lengths 5, 5, 9 and 7 with the enable argument clear. After the weapon and named controls, up to two extras can be hidden. The final area-dependent request passes the low byte of the area word.

HGF008 uses a stack key, a profile and an optional resolution. With no result it submits nothing. A returned object receives a hide request. Keep that endpoint separate from the [five-window reset](../weapon_hud/eligibility.md).

Two other timers are easy to confuse.

- HGF010 returns a separate object for HGF009. A zero halfword skips the entire update, including the byte at offset three. A positive halfword decrements, clears that byte and retains the remaining count only if the state service returns two.
- HGF001 reads a float at `HUD + 0x6E0 + 0x60`. The pass requires permission, a positive timer and a veto byte at `+0x76` different from one. When the quest byte at JPN `+0xDD69` or Western `+0xE571` equals one, both notice groups receive zero, **but time still advances**. An expiry with a second permission check clears the float, requests zero for both groups, clears three pairs and resets a separate byte.

The test starts the second timer at zero, half a step, one step and two steps. It checks the flags, each request argument and the resulting bytes. Actual rendering and the trigger that arms the first timer are separate questions.
