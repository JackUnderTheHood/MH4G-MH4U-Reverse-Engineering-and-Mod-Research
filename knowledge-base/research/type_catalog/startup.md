# Where the game starts registering types

Start from [the ordered startup slots](../../objects/startup-slots.tsv). The same Thumb reader is reached at `0x001013B8` in all three stock programs. Look up `IRF001` for the evidence. The reader loads two distances relative to its own code. The second points just past the last cell in the read-only segment. Match this reference independently in each program, then follow the reader to check the result.

| Program | First cell | End, exclusive | Slots | ARM targets | Thumb targets | Entries reaching the registrar |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Japan | 0x00E9E3A0 | 0x00E9F250 | 940 | 937 | 3 | 676 |
| US | 0x00EBEEA8 | 0x00EBFD90 | 954 | 951 | 3 | 690 |
| Europe | 0x00EBEEA8 | 0x00EBFD90 | 954 | 951 | 3 | 690 |

For a four-byte cell at address `P`, add its little-endian displacement to `P` modulo 2³². Bit zero of the sum selects Thumb. Clear that bit to get the first physical instruction address. Store the mode alongside that address. Do not add the displacement to the start of the table.

## What executed

The first replay runs the stock Thumb loop. It enters each destination in the selected state and supplies a return before the destination executes. Each observed slot, target, mode and return edge has to match. Five short synthetic tables exercise empty, single, repeated and interleaved calls. An empty list must perform no call. The three Thumb targets at the end matter even though the registration groups here use ARM.

A fresh instance then runs each group with direct calls to the independently located [type registrar](../file-types/dispatch.md). The executable segment stays read-only. Initialized game data is writable in the isolated guest copy. Uninitialized globals start at zero. The selected groups run in slot order. A scan of call sites only proposes membership. The recorded link register and observed return check each site and its order within a group.

## Failures that changed the method

- Starting at the nearest register save missed loads before the save. In Japan the first load at `0x00CFFE3C` matters even though the save is at `0x00CFFE40`. Use the target from the table.
- Treating all initialized bytes as read-only blocked legitimate descriptor stores. The writable portion starts on the next page after read-only data. Leave instructions and the read-only segment protected.
- A 15,000-instruction test reached the registrar but stopped during a later loop. The complete 2,048-element setup returned after 47,554 instructions in each program. The dedicated check allows 100,000 instructions and requires restoration of the stack and return address.

The first pass proves dispatch. The second proves the recorded direct registrations in controlled memory. Neither is a boot test. The remaining startup bodies were intercepted at entry.

[How the descriptor changes](descriptor.md) · [Ordered groups](groups.md) · [Regional differences](regional.md)
