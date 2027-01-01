# What actually runs after a program change?

A **program** selects a directory of script entries. An **action** is a group and ID requested by a command in that stream. A program number and an action group can have the same numeric value. They live in different fields. SEF021 to SEF038 follow each change.

## Directory and saved state

1. J12-16381 checks a program pointer. J12-16430 checks one additional entry pointer. A nonzero result supplies no verified length. Validate both indices against the [stock directory](../programs/commands.md) or the actual override first.
2. J12-15841 copies the previous program and entry to +0xB94 and the cursor to +0xB98. With the prior mode enabled and J12-16499 false it also preserves +0x1DC at +0xB9C. It installs the selected script, then writes one to +0x3E2 and +0x1DC.
3. J12-16339 follows saved program numbers. Program 1 consults the preceding normal frame. Program 10 follows +0xBA0. Programs 2 and 18 follow +0xB50. Reject an invalid depth or a cycle before using the same walk in a tool.
4. On the alternate scheduler J12-16382, a null cursor skips both calls. Otherwise the interpreter receives mode one and a pointer to an initially clear byte. The follow-up sees the returned cursor already installed, even when it is now zero.

## A failed call still consumes a frame

Command 0x14 selects program one. J12-16380 receives a return address in R2 and a stack selector in R3. The normal depth byte is at +0xB5C, with frames at +0xB60. The alternate depth is at +0xBC8 with frames at +0xBCC. Each side has six eight-byte rows. The program and entry occupy bytes zero and one. The return pointer starts at byte four.

The tests vary depth from zero through six on each side. At six the last row is reused. With an absent directory the old cursor and pair survive, but the return row and depth still change. On the normal route the prior halfword at +0xB90 also moves to +0xB92 and the requested entry takes its place. Retrying after looking only at the unchanged cursor can overwrite a continuation.

Command 0x20 follows a different path. In the normal first-frame example it saves the return pointer at +0xB24 and changes to entry one of program zero.

## Correction to the historical opcode table

The preserved [opcode table](../../data-tables/ai/opcodes.tsv) is useful for lengths. Its `native_edge` cell for `mh4.ai.opcode.00` conflates two request paths. SEF029 supersedes that cell. The group and ID operands remain correct.

| Test | First destination from Japanese J12-16519 | Boundary |
| --- | --- | --- |
| Normal, group 7 and ID 18 | J12-16505 via 0x009392B4 | Calls the acceptance routine with reason zero. A global signed byte becomes an extra stack word. |
| Alternate, same operands | 0x00900228 via 0x00939288 | A separate call with the same group, ID and reason in the test. |
| Group zero, ID 255 | 0x0091F0D8 via 0x009392A0 | Separate branch seen in the binary. Outside the five interpreter runs. |

The [immediate and deferred helper](../programs/binding.md) at 0x0093864C still exists. Its own admission test and reason five belong to that route. Applying them to every script request would change the interpretation of a trace.

The [probes](../../tools/selection_probes.py) run ordinary and alternate requests with and without a program-one call and a normal request after a program-zero change. The test checks cursor progression up to the action boundary. It intercepts acceptance and does not establish an animation, collision or damage event.
