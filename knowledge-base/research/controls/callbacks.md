# Four released control policies

Rebuild the six profiles with [the private reproduction procedure](../../../docs/reproduce-128.md). Run [control_policy.py](../../tools/control_policy.py) with the private build configuration and linked image directory. The 2,603 synthetic calls per profile start in the actual linked callbacks and stop at the address after the displaced instruction. The test compares the stack, saved arguments, floating-point registers, continuation and the applicable general registers. Q18 invokes an actual function and may clobber caller-saved state. The other probes check the link and status flags as well.

| Feature | Cases per profile | What changes the result |
| --- | ---: | --- |
| Q11 | 245 | 25 activations, 100 HUD reads and 120 expiry paths. For a matching local player, work pointer and slot at level 1 or 2, the enabled activation changes 3,900 to 18,000. The marked slot survives a switch change. Another owner, slot or HUD return address falls back. The matching expiry consumes the marker once. |
| Q14 | 1,040 | The 84 embedded IDs match the native rotation groups. Each of 130 inputs is checked against four incoming values with the switch on and off. Only eligible IDs with the switch on get the comparison flags for zero. Progression and list display remain separate. |
| Q16 | 864 | An existing request, disabled switch, wrong owner, wrong context, missing pad or absent START edge prevents a new call. The actual native request still checks phase and remaining time. The probe reads the final request byte and counts calls even when the output stays the same. |
| Q18 | 454 | Six validated Charge Blade rows can choose the screen-aligned helper. Changing any tested halfword except the third redirects the call. The third is ignored by this filter. Wrong owner, class, stick, sector or row also takes the normal path. |

Q18 preserves **Down plus X**. This test starts after the native button and timing checks. With the player facing a quarter-turn away, a downward input distinguishes the two helpers even when their common strength threshold passes. The test also watches entry counts so that a coincident return value cannot hide a route error.

Return to [direction math](directions.md), [status publication](status.md) or [menu gates](menus.md). CYF053–056 identify the linked outputs, regional source fragments and checks in [the evidence table](findings.tsv). These results describe CPU behavior with supplied state, without a live pad, HUD image or wall clock.
