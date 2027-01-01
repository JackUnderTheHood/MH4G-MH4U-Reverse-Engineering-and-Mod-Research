# When a guard becomes eligible

Start with the [earlier contact experiment](../guard/guard-contact.md). The historical wrapper hid mask `0x10` and the attack still produced a spark. An effect is a poor indicator of whether the native test accepted the contact.

The regional probe calls `J12-19894` with the player in R0 and the incoming direction in R1. The direction comparison wraps to 16 bits. Use `u = (work_heading - incoming + 0x4000) & 0xFFFF`. The caller still decides how to use the Boolean.

| Body kind at `+0x31` | Direction rule without the bypass |
| --- | --- |
| 1, 4, 15 | Accept from `0x0E39` through `0x71C7` inclusive |
| 0, 3, 9, 14 | Reject from `0x8E3A` through `0xF1C6` inclusive |
| Remaining sampled values through 16 | Reject before the direction comparison |

Test the endpoints and the nearest values on both sides. Replacing the inclusive comparisons with a rounded angle in degrees can change an endpoint.

1. Follow the player at `+0xA29C`. A negative signed value at work `+0x4C4`, a blocked action byte or bit eight at `+0x4BC` rejects early. The test covers all 256 action bytes.
2. Mask `0x20` at `+0x4BC` requires selector 101 or 12. The body comes from player `+0xE30`. Kinds 4 and 15 also require an accepted class and bit in the equipment view at body `+0x1C0`. An unsupported class can return minus one, so use the actual comparison against one.
3. The current stamina threshold here is 150 in the native floating field. A clear direction mask and a value of 149.5 still fail. Mask `0x40` at `+0x4BC` skips only the bearing test.
4. Mask `0x10` at work `+0xF0` supplies one positive condition. A virtual callback or a command under selector 257 can also qualify. Class six with certain action codes skips those alternatives. The tested positive command rows for kinds 9 and 14 also pass through a window check. Its actual timing policy is outside this probe.

The controls vary one flag at a time and combine the flags with threshold, selector and facing changes. They do not settle which incoming bearing a particular monster animation delivers or which later reaction the guard produces.
