# The quest manager, its counter and its result record

Start from the same manager used by the [hunter checks](../hunters/gauges.md). A readable word can still belong to the wrong field. In particular, reusing the Japanese code offset in MH4U reads the counter below it. This affects [Flattened Terrain in v1.2.8](terrain-policy.md).

## Follow one quest through the manager

| Address or member | JPN 1.2 | USA and EUR 1.1 | Role |
| --- | --- | --- | --- |
| Global pointer cell | 0x00F9FB1C | 0x00FBEFFC | Dereference once |
| Selected group | +0xAD0E | +0xAD0E | Byte used by the intro selector |
| Phase and qualifier | +0xAD22, +0xAD23 | +0xAD24, +0xAD25 | Separate bytes |
| Decreasing counter | +0xAD48 | +0xAD4C | Signed halfword |
| Current code | +0xAD4C | +0xAD50 | Four bytes. Some consumers narrow to 16 bits |
| Limit input | +0xAD58 | +0xAD5C | Used by the derived count branch |
| Mode flags | +0xAD60 | +0xAD64 | Bit 30 chooses the count source |
| Member storage in the setter | +0xB408 | +0xB40C | Address inside the owner |
| Inline resource | +0xD410 | +0xDC18 | Used if the current slot is empty |
| Current resource | +0xD480 | +0xDC88 | Pointer. Resource +0x64 points to member bytes |

J12-20069 has a caller path that takes a halfword from its own input at +0x3C and calls J12-14064. That callee receives the manager in R0 and the code in R1. It reuses the resource if present. Otherwise it installs the inline object. It links the member first, then writes all four bytes of the code. The tests compare the entire synthetic manager, including the two neighboring words. They exercise both choices of resource. High bits survive at this boundary.

J12-13786 clears the backing pointer before it drops a non-null resource. It clears the code even if the resource is absent. The wrapper J12-13759 also clears the two phase bytes, the mode word and two other slots. The fixture leaves unrelated objects empty and intercepts the cleanup calls. A cached resource pointer must be revalidated after this transition. These checks cover the detach path, not allocator ownership. See QNF001–003 and QNF031–037 in the [evidence table](findings.tsv).

## Separate the branches

- J12-13836 recognizes 11023, 11024 and 11038. A high-bit variant fails. The [intro code](intro.md) uses a narrower comparison at some other sites.
- J12-14060 can override the signed fallback byte for code 100. The count at +0xAD20 is signed. A value below 19 or a nonzero override byte selects one. Read QNF038–040 before interpreting negative return values.
- J12-13957 leaves both the code and the second halfword next to the counter intact. With code 102, starting at 101 and debiting 2 gives 99. Code 100 blocks the same debit. This independent write test distinguishes the two fields.
- A positive counter update narrows the difference to a signed halfword. A result at or below zero sets session +0x2E60 and requests expiration with arguments 2 and the word at manager +0x803C. A positive result can trigger one warning. Below 100 the old value must have reached 100. In the next two bands the cutoffs are 300 and 500. The calls supply 17 and respectively 10, 30 or 50. A large step does not report every threshold it crosses.
- After a change the path probes the roster. A stub returning no actors receives slots 0 through 31. The real lookup J12-13578 checks only the signed upper bound. A controlled negative input reads before slot zero. Callers should constrain the index to 0 through 31 and check the returned pointer.
- J12-13843 chooses how to request phase five. When the session predicate returns nonzero, bit 30 is clear and the qualifier is not six, it forwards five as a stack argument. The other path stores it before the tail call. Both destinations are intercepted.

The counter's unit, the normal debit rate and downstream effects remain open. The warning arguments do not establish a time scale.

## The result is a projection

J12-13908 writes to a destination supplied by a helper. With mode bit 30 clear, the tested count is the manager limit times 60 times the truncated rate, minus the word at +0x803C. With that bit set it copies the count at +0x8040 instead. For positive test inputs the quotient equals the count divided by the truncated rate and then by 60, discarding fractions. Rates 30.0 and 59.75 were artificial controls. No clock unit or production rate is assigned.

| Offset in the result | Read as | Meaning on the tested paths |
| --- | --- | --- |
| +0x00, +0x04 | Two words | Selected count and quotient |
| +0x08 | Word | Session +0x48 |
| +0x0C | Halfword | Low 16 bits of the current code |
| +0x0E | Byte | 1 for phase 4 or 7, 2 for 5, 0 for tested phases 0 and 8 |
| +0x0F | Byte | Direct count selected |
| +0x10 | Byte | Only the direct branch tests the marker against one and writes the result |

A sentinel at +0x10 survives the other branch. A reader must use +0x0F before interpreting +0x10. The destination size, phase-six effects, non-null phase-four follow-up and negative quotients remain open. QNF004 and QNF041–051 describe individual fields.

## Reproduce

The [stock tests](../../tools/quest_probes.py) recover entries from independent executable spans and direct calls. The detach wrapper is located relative to a uniquely recovered next function using separately checked lengths. Its call to the detach entry, separate runs of both functions, and distinct reset footprints check that inference. The older Japanese range can include later helper code. The test names the entry behavior only.

```text
python -B knowledge-base/tools/entry_checks.py --config PRIVATE_CONFIG
```

Use the exact three stock programs and the [offline dependencies](../../../docs/rebuilding.md). The quest group has 1,325 launches per program. The [ledger](../../regional/experiments.tsv) counts direct harness entries once. It excludes nested calls from those totals.
