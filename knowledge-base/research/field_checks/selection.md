# Where the spare whetstone enters the stock flow

A spare row can change the way a count is drawn. A sharpening action has its own state and motion requests. Test the two separately. For the source that joins them, start at [the regional adapter logic](../../../qol/src/q12_whetstone.inc) and [the original Q12 study](../qol/04-sharpness.md).

## Count on the HUD

The local stock code at QF471 loads an unsigned halfword from the row at R5. In all three programs, exactly nine values select the byte store of 255 at R4 +0x19. They are 0x4D5 through 0x4D8, 0x6BD and 0x715 through 0x718. Other values leave the byte alone through the local exit. The word after the key starts with 0x6BD in every test, so reading a neighboring halfword would give the wrong answer.

The whetstone key 0xA8 falls outside that set. The adapter checks whether the displayed slot is the spare it owns. The positive path selects the stock destination at J12-20151 +0x6B4. The expanded bar at QF468 instead starts at a call inside IBF001. That callback also needs the selected slot from the saved stack at +0x24. Testing only the item ID would include ordinary stones.

The earlier refresh hook QF469 is a separate decision. At J12-19106 +0x1D4, a zero first answer skips the second check. A nonzero second answer also bypasses the hook. A nonzero first answer and zero second answer reach the actor handoff at +0x200. The next two calls each receive that actor. The answers are controlled by stubs. Their frequency in play is unknown.

## Start of sharpening

QF179 has its own prologue within the inventory range labeled J12-19851. The tested code begins at +0x12C0. Take the state pointer from actor +0xE30. A phase byte of zero reaches QF476, sets +5 to one and clears +6 and +7. Subsequent calls receive the actor with arguments zero, 0x200000, then motion 0x20D. The virtual call through slot +0xC8 receives zero.

When the call with argument 0x32 returns zero, the last byte stays zero. The fixture deliberately leaves the other pointer null there. On a nonzero answer, take the pointer at actor +0xA29C. The low three bits of its halfword at +0xBC give the following result.

| Bits | Initial value at state +7 |
| --- | ---: |
| 0 | 1 |
| 1 or 2 | 2 |
| 3 through 7 | 3 |

A nonzero answer to the later call with argument 0x67 adds one. Changing the thirteen high bits together had no effect. Initial phases 2, 3 and 255 return without this setup. Phase one reaches QF475 and follows another path. Roll admission, item consumption, animation completion and elapsed time are outside the setup replay.

## A field address is different from a count

The damage study DF157 identified a registration routine. At J12-19536 +0x1928 the test supplies R5 as actor +0xA000, consistent with the addition at +0x200. The code loads a pointer from R5 +0x29C and passes the address at that pointer +0x51E to the stock property builder. At handoff the temporary record holds a name pointer, tag 9, the actor and the field address. Changing the value leaves this address unchanged. Changing the work buffer changes it. The final insertion is intercepted.

The [weapon HUD replay](../../tools/weapon_hud_probes.py) supplies the other half of the picture. WSF036 tests this signed halfword for ordinary availability. WSF037 uses +0x520 for the special case. WSF038 supplies the number from +0x52A. Neither the registration name nor a positive test establishes a live Gunlance ammunition count. The monster gauge in RTF052 has a different owner despite the same offset.

Two earlier damage leads also have stronger evidence elsewhere. Follow DF163 to HF165 and GUF001 for font lookup and fallback. Follow DF164 to TF043 for publication of a layer pointer before later writes. A published pointer alone cannot prove completed initialization or GPU output.

## Repeat the checks

Use [private matching program images](../../../docs/development-environment.md).

```sh
python -B knowledge-base/tools/selection_blocks.py --config ../private/local.json
python -B knowledge-base/query.py --id WCF119 --details
```

The [probe](../../tools/selection_blocks.py) checks 65,536 HUD keys, nine refresh decisions, 147 setup calls and eight property constructions per region. Each isolated span has a unique match in each program after masking relocated calls. The setup returns through its own epilogue. The other tests stop at named local boundaries. These results cover internal code only. They leave the encompassing regional grades unchanged.
