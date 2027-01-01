# How equipment presets and appearance sets stay in step

A player who moves an equipment set may exchange two occupied rows. Both native rows must survive. An appearance mod must also exchange both private looks and their colors. This explains why a one-way copy would lose a set.

## Follow the operation

[AF194](../appearance/findings.tsv) identifies the equipment menu dispatcher at `J12-18213`. Each of its three calls passes the menu state in r2. The handlers read row and page at +3 and +4. The selected index is row plus eight times page. They call the same bounded row lookup, then reach different operations. The old menu can also open the keyboard or cancel a change.

| Operation | Dispatcher call | Handler | Operation call | Native operation | Hook after return |
| --- | --- | --- | --- | --- | --- |
| Clear | 0x00A5D70C | J12-18317 | 0x00A6F0A4 | J12-21764 | 0x00A6F0A8 · OutfitClearHook |
| Write | 0x00A5D6D4 | J12-18318 | 0x00A6F69C | J12-21838 | 0x00A6F6A0 · OutfitWriteHook |
| Swap | 0x00A5D6F0 | J12-18319 | 0x00A6FD68 | J12-21791 | 0x00A6FD6C · OutfitMoveHook |

The native operations give independent evidence for each handler's role. The adapter checks the preceding call, the hook site and the following word. The callback replays two displaced operations. The shared menu result in r0 does not imply that any particular change took place. See NDF001–NDF012 in the [finding table](findings.tsv) and NDS001–NDS005 in the [input register](sources.tsv).

## Read the right object

The native save body begins at character owner +0x58. Its 40 presets begin at **body +0x12602**. The lookup at `J12-21729` returns zero for a slot outside 0–39. `J12-21790` treats a leading 0xFFFF as empty. A valid row address alone says nothing about occupancy.

| Offset in an 86-byte native preset | Size | Use |
| --- | ---: | --- |
| +0x00 | 14 | Seven 16-bit equipped indices. The write operation reads body +0x104 through +0x110. |
| +0x0E | 28 | Label buffer. Reset supplies the one-based row number to the default label helper. |
| +0x2A | 42 | Seven six-byte details. Source records start at body +0x173E with a 28-byte stride. The copy uses the six bytes beginning at record +6. |
| +0x54 | 2 | Unknown trailing bytes. Preserve both. Write and the tested reset path leave them alone. Swap includes them. |

A write falls back to a six-byte clear for an index of 1,500 or more. Reset writes the seven absent indices and clears the details. A swap masks each argument to eight bits and checks both resulting indices, saves the first full row, copies the second over the first and restores the saved row to the second. The count and stride distinguish this storage from the appearance journal. The [field evidence](findings.tsv) is NDF041–NDF046. Retain the older evidence about [appearance bindings](../appearance/README.md).

## Keep the mod transaction separate

The write callback receives the slot in r6. Clear uses r5. Swap uses r5 and menu state +9. The adapter translates them to actions 0, 1 and 2 respectively. The handler validates the action, both required slots, owner, cabinet readiness and profile. It captures a look on write, clears the cached entry and 20 bytes of tones on reset, and exchanges both cached rows plus five tone words on swap. If the cache was just seeded from the already updated native rows, another exchange would undo it. The seeded swap path returns early.

Pigment has a separate entry at `J12-17436`. The four installation points can be found in [the regional site register](../../regional/hook-map.tsv). NDF050 compares the recorded ELF identities. This evidence covers binary identity and control flow. Recheck both players' visible equipment, invalid bindings, cancellation and reload separately before claiming a gameplay result.

## Regression checks

The [CPU model](../../tools/replay_native.py) fills every row with distinct data. It compares all 40 writes and 40 resets as well as both guard areas. The reset intercepts only the localized label generator and checks its destination, size and one-based ordinal. The other writes, zero fill and full swaps run from the stock program. NDF052 records the two trailing bytes. A direct lookup rejects 256 while the exchange takes its low byte and sees zero. Check the original input before either operation.
