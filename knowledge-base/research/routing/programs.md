# The first available program and the next cursor

Read [program binding](../programs/binding.md) first. With one owner, look up common state at `+0xE28` and the active directory at state `+0xB04`. These probes use the real chooser with a recorder at the commit boundary. Directory entries are four-byte pointers.

## Setup order

J12-16409 checks the following normal programs in order. A missing directory slot lets the following route compete. The priority test makes all later gates true, then removes successive leading slots.

| Program | Additional condition |
|---:|---|
| 13 | Positive `+0x78B8` |
| 20 | Request bit 4 at `+0x559` |
| 8 | Either `+0x5DC` or `+0x5E4` positive |
| 14 | Current group 16 |
| 9 | Mode byte `+0x51C` equals three. A separate bit can instead run recovery and restart selection. |
| 16 | First hunter predicate |
| 21 | Special peer predicate |
| 19 | Pending byte at `+0xBBC`. Selection consumes it. |
| 0 | Final normal fallback |

When no fallback exists, the normal cursor and selector pair clear. Absence of directory 20 also clears its request bit. Modes zero, one and two set up normal only, both, and alternate only respectively. J12-16239 forces one. Alternate setup uses program 15 or records the empty pair (15,0) with a null cursor. The outer setup falls into J12-16410 for further counter resets.

The first hunter predicate rejects exactly one at `+0x53A` and requires a nonzero `+0x53B`. The second rejects bit 5 at `+0x7E80` or positive `+0x7AE0` and requires membership in the native peer set. Each also requires a virtual condition, state `+0x34C` equal to one and a successful hunter check. Fixtures include an empty first slot. No rank among several eligible hunters follows from a successful predicate.

## Scheduling

J12-16238 can clear a marker and return before reading the normal cursor. Test area zero, low owner bit, resolved program other than 13 and a nonpositive `+0x78B8` together. A missing cursor otherwise returns zero. A positive `+0xB10` at entry consumes this turn, even when subtracting the owner step reaches zero.

With a ready cursor, a directory and predicate can preempt the current program with 12 unless it already resolves to 12. The normal interpreter receives a zero-initialized output byte. Its returned pointer replaces `+0xB08`. A zero output byte clears the lane marker and returns one. A nonzero byte returns zero. The probe controls both interpreter outputs. It also resolves saved program selectors 1, 2, 10 and 18 before the early exit. See `SEF023` for saved program reads and `SEF028` for the interpreter.
