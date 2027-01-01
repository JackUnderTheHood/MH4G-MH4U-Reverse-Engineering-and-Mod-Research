# What actually reaches Q17?

QF492 is a call site inside HGF001. QF194 and BHF001 describe its **callee**. The stock path reaches the call only after earlier decisions have admitted the frame. A separate part of the HUD can still update without that call.

| Build | Frame dispatch | Stock call | Address immediately after it |
| --- | --- | --- | --- |
| JPN 1.2 | `0x00B6C498` | `0x00B6C658` | `0x00B6C65C` |
| USA 1.1 | `0x00B8266C` | `0x00B8282C` | `0x00B82830` |
| EUR 1.1 | `0x00B826BC` | `0x00B8287C` | `0x00B82880` |

1. Resolve the controlled actor and read body byte zero. An inactive body ends the call immediately. A zero session byte instead selects [bulk hiding](reset.md). Read `+0x2F0D` on JPN and `+0x2FB1` on USA or EUR. The tests put opposite values at these two positions.
2. Add the current tick to a shared fraction. For each whole unit, increment the HUD word at `+0x738` and retain the fractional part. For example, 0.75 plus 2.5 advances three steps and leaves 0.25. This counter is distinct from both [status rotations](cycle.md).
3. Run the [selected item update](../tool_awards/selection.md) with HUD `+0x1AA` and `+0x1AE` as the two receivers. Save byte `+0x734` at `+0x735`, clear the former and start another update.
4. Read the **old** interruption flags. Any nonzero first flag and exactly one in the second flag cause separate service requests. Resolve the local work at `+0x9DC` and `+0x9DE` to form new flags at HUD `+0x1BE` and `+0x1C5`. A missing actor or a veto from BHF004 can clear both. The later [frame](../battle_hud/frame.md) sees the new values.
5. A zero result from DMF009 selects the stock call at `+0x1C0`. The alternative issues separate hide requests. Both paths can still reach the actor loops and timer handling. Test the call address and the actual target together.

The [Q17 wrapper](../../../qol/src/q17_sharpness_hud.inc) can continue to the original callee directly when the feature is off and no earlier layout or blade needs cleanup. The active path restores offsets and the blade, calls the original frame, preserves its return and then updates or hides the custom HUD. Compare the [stock tier clocks](../sharpness_hud/tiers.md). The replay here runs stock code to the observed call, controls the receiving endpoint and checks the remaining dispatcher. It does not test a frame on a running console.
