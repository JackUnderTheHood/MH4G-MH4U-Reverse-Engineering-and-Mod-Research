# Following 35 and 99 through the ammo widget

**The selected-ammo quantity comes from the inventory row.** A separate [weapon number](../weapon_hud/numbers.md) takes a signed value at work `+0x52A`. Both can reach the same text service. Watching that service alone loses the distinction.

| Trace site | JPN | USA | EUR |
| --- | --- | --- | --- |
| Row update | `0x00B72168` | `0x00B8833C` | `0x00B8838C` |
| Call to quantity getter on the decimal route | `0x00B726B0` | `0x00B88884` | `0x00B888D4` |
| Return with selected index | `0x00B726B4` | `0x00B88888` | `0x00B888D8` |
| Text request | `0x00B72720` | `0x00B888F4` | `0x00B88944` |

The [old JPN observation](../damage/native-cro.md) involved a manually supplied 35 and a later restoration to 99. The controlled test supplies those values in synthetic inventory rows from the beginning and leaves the native count getter active. At the getter call the quantity is about to be read. At the return, R10 still has the slot number and R0 has the signed result. The text call receives a control in R0, an owner in R1, a UTF-16 buffer in R2 and length in R3.

To reproduce this distinction with the private stock inputs, follow `ammo_hud_probes.py` through the [entry checks](../../tools/README.md). The count matrix varies slots 0, 5 and 45, eight quantities, six IDs and the presence of an update link. It keeps the other work value at 42. With ID 88 the returned 35 and 99 reach the same receiver as two digits. With 7 the string has one character. A synthetic −2 gives a minus sign and a digit. No interpolation or damage capture occurs.

A missing actor returns before selection. A missing slot uses 255. A zero ordinary count can blank the row. ID 87 returns 30 even with a stored zero. See the [symbol and label conditions](symbols.md) before assuming the quantity getter failed. These calls stop at the text request and do not repeat the screen observation.
