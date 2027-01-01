# Finding the right generator class

[The class registry](../../formats/generator-classes.tsv) links each branch to its allocation wrapper, constructor and deleting entry. It also lists each program's table pointer and the targets for virtual +0x18, +0x1C and +0x2C. A slot target is an address to investigate. The dispatch checks alone cover the calls up to those services.

## Select a row

Read the low byte of directory word +4. For 0, 1, 2 and 25 the test at directory +0xC is mask 0xF0. `low` means that intersection is zero. `high` requires a nonzero intersection. `any` ignores these four bits. The `aggregate` entry has no ordinary key. The special check for 25 precedes the general switch, so reading the switch table alone misses it.

The accepted ordinary kinds are 0 through 7, 9, 10, 11, 15, 16, 20, 21, 23, 25 and 26. An accepted unsupported value reaches the same failure bit as unavailable storage. A rejected row never reaches the switch. The probes use every byte value with each of two flag words and ten additional single-bit tests per switchable kind.

## Identify nearly identical functions

The allocation wrappers differ mainly by a class descriptor. The constructor usually installs a table after a shared initializer. Its deleting slot references the matching pool descriptor. Recover the branch in each program, inspect the table, check the descriptor on both sides and vary the returned pointer. A shared body shape cannot tell the classes apart.

| Condition | Bytes requested | Verified detail |
| --- | --- | --- |
| Either type 25 route | 584 | The alternate constructor sets +0x214 mask 0x08000000 after the standard one |
| Other ordinary classes | 448 | Extended base J12-05937 after common J12-05550 |
| Single aggregate | 448 | Its own table, independent of the selected row type |

The service fixture assigns distinct pool tags, checks three fill patterns, detects a modified guard and verifies disposal before returning the object. The CPU constructs real class instances in temporary memory. Tests of the switch supply controlled row initializer results. They do not create a GPU particle.
