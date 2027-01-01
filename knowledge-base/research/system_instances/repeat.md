# What happens on a second request

A caller can receive a new object even while an earlier one is still installed. The normal `sQuest` creation path demonstrates this in all three programs.

| Check | Japan | Each Western program |
| --- | ---: | ---: |
| Allocation amount in bytes | 60,088 | 62,144 |
| Distinct bytes written with an empty cell | 22,936 | 24,986 |
| Instructions on that path | 10,651 | 10,826 |
| Distinct bytes written with an occupied cell | 122 | 122 |
| Stores on the occupied path | 45 | 45 |
| Instructions on the occupied path | 1,053 | 1,053 |

Each instruction count starts at the factory, includes the synthetic allocator visit and ends on return. A store counts even when it writes the value already in memory. A repeated write to one address contributes to the distinct byte count once. Do not treat the remaining bytes as free space.

## Changing one condition at a time

1. Grant a fresh buffer. Check the returned pointer, the published address and the final type. Change the notice byte to a recognizable nonzero value.
2. Refuse another request. It returns zero, leaves the original cell installed and does not alter the earlier object.
3. Grant a different buffer. The factory returns the new address while the published cell continues to point to the original instance. The new notice byte keeps its test fill.
4. Enter the constructor directly on a separate buffer and then on the installed object. Both paths keep the existing cell. The marker on the installed receiver survives.
5. Clear only that cell. The same receiver now takes the longer path, resets the marker and installs itself. A fresh request with the cell cleared reproduces the initial behavior.

This separates an occupied global from receiver identity. The result is scoped to the tested paths. It cannot establish how often the game requests another manager, or when a caller is allowed to destroy one.

## What changes in other systems

Across the 103 completed regional cases, 94 replaced the observed pointers, three retained the old quest pointer and six had no direct surviving pointer store in the monitored globals. `sSoftwareKeyboard` and `sLtPrimitive` account for the last six. An indirect reference could still exist.

`sToolBase`, `sTool` and `sMhTool` share one location. `sUnit` and `sMhUnit` share another. `sCec` and `sMhCec` share a location and `sMhCec` also writes another one. Check both `cell` columns in the [table](../../objects/system-creation.tsv). Use the [final dispatch](accessors.md) to distinguish these classes.
