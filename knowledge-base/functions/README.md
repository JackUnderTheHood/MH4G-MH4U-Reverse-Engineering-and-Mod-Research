# How to read a native function

Look up a Japanese address, original alias or stable number. The index covers MH4G JPN v1.2. To look up a start from any of the three builds, use the [regional function table](../regional/cross-reference/README.md). A name describes a documented role at one entry. It can leave the complete calling convention, all side effects or the last instruction open.

```sh
python -B knowledge-base/query.py --address 0x00BD1BA8 --details --limit 8
python -B knowledge-base/query.py --id J12-21199 --links calls --direction out
python -B knowledge-base/query.py --id FUN_00919598 --links calls --direction in
python -B knowledge-base/query.py --native --status unknown --tag high_fan_in
```

For example, `0x00BD1BA8` is inside `J12-21199`, whose listed entry is `0x00BCFBEC`. Several old Life and damage cards point into this same range. The comparison at `0x00BD1BA8` reads eligibility in `r1`. The signed hit amount is a separate stack local. The HP call is at `0x00BD1C08`. The later [presentation hook](../indexes/regional.tsv) at `0x00BD1C18` and the [function entry](../regional/entries.tsv) each have their own western mappings. We have no mapping here for the comparison itself. See [Life admission](../research/life/native.md) and [the HP path](../research/damage/damage-arithmetic.md).

## Which file answers my question?

| File | Meaning |
| --- | --- |
| [Listing coverage](listing-coverage.tsv) · [source comparison](listing-review.json) | How many rows the old database counted, how many of them carry data labels and which listing rows were left out |
| [Original identities and counts](inventory/) · [input identities](structure.json) | All 26,246 source rows in address order, with listing line numbers, boundaries, historical metrics and 42,190 tag assignments |
| [Preferred names](names.tsv) | 3,399 reviewed entries. The authority column cites the grade A record or records that support the stated role at the exact start. |
| [Research links](research.tsv) | 4,697 entries with at least one placement, including review-only locations. Entries without a row are still in the inventory. |
| [Original cards](../indexes/functions.tsv) · [contracts](contracts.tsv) | 159 historical records with input assumptions, returns, ABI notes, aliases, rejected interpretations and open questions |
| [Earlier links](legacy-links.tsv) · [current associations](associations.tsv) | The original scan linked 37 records to 19 functions. The later join places 166 card rows against 135 distinct ranges and retains ten unresolved cards. |
| [Review packets](queue.tsv) | Packet number, stable review ID and native ID are different. [Packet 010](../research/methods/identity-recheck.md) belongs to review ID 007. |
| [References](references/) · [call counts](calls/) | Individual cross-references and per-function totals of checked calls and unresolved targets |
| [Transfer checks](transfer-check.json) · [exceptions](transfer-exceptions.tsv) | Static comparison of recorded source and target addresses against the identified JPN image |
| [Entry map](../regional/entries.tsv) · [hook map](../regional/hook-map.tsv) | Separately supported regional addresses by role. Blank values remain unknown. |

## Browse by stable number

The number after `J12-` is the integer ID in the native database. For example, `J12-00173` is database row 173. The numeric source and target columns in the reference files use those integers. An empty endpoint has no established owner.

| First to last ID | First to last ID |
| --- | --- |
| [00001–03500](inventory/000001-003500.tsv) | [03501–07000](inventory/003501-007000.tsv) |
| [07001–10500](inventory/007001-010500.tsv) | [10501–14000](inventory/010501-014000.tsv) |
| [14001–17500](inventory/014001-017500.tsv) | [17501–21000](inventory/017501-021000.tsv) |
| [21001–24500](inventory/021001-024500.tsv) | [24501–26246](inventory/024501-026246.tsv) |

The historical TSV left every `semantic_status` blank. Its companion SQLite inventory used `U` in all 26,246 rows. We checked the difference for every row and represent this baseline as `U`. The original aliases retain the spelling `FUN_` followed by eight hexadecimal digits. A structural hint such as `leaf`, `high_fan_in` or `vtable_or_function_pointer_hint` carries no semantic grade.

The listed end is the last recorded location, which can be the start of an instruction. The lookup tests the inclusive interval as supplied. `legacy_bytes` preserves the old size calculation. Do not treat it as a measured number of executable bytes. The last row, `J12-26246` (`FUN_0106c11e`), starts at `0x0106C11E` and ends at `0x00DFFFFA`. Its original size is negative. We keep it with `range_status=reversed` and allow direct ID, alias or start lookup only. We infer no range or body for it.

## What does the instruction count measure?

The `instruction_count` column counts rows in the old database's `instructions` table. That table includes addresses and other data. For example, `J12-21199` has 3,267 indexed rows, including 107 with explicit data labels. Subtracting those 107 still cannot establish how many instructions execute.

The [listing check](../tools/verify_listing.py) read 4,051,400 lines. All 26,246 header aliases and all 3,379,263 indexed locations matched the original lines. Nine indexed locations precede the first function header. The other 3,379,254 fall in the original line intervals. For each ID, [listing coverage](listing-coverage.tsv) records four more measurements.

| Column | What it measures |
| --- | --- |
| `data_markers` | Indexed rows labeled `undefined2`, `undefined4`, `addr`, `uint` or `float`. There are 162,238 in 19,629 intervals. Other data can still be present. |
| `listing_only` | Address lines present only in the listing. There are 40,942 in 1,702 intervals. These include 34,828 labeled `??`, 5,605 labeled `ds`, 334 labeled `undefined1` and 175 other rows. |
| `after_end` | A subset of `listing_only`. These 2,013 rows in 334 intervals occur before the next header but beyond the recorded end address. Keep the end address fixed. |
| `first_db_delta` | Distance in bytes from the original start to the first indexed row. `J12-26234`, `J12-26235` and `J12-26244` each start with two single-byte rows that the old database skipped. Their delta is 2. The final entry has no address rows, so its delta is `U`. |

For example, `J12-00005` has two extra lines beyond its listed end. A search by address still uses the original range. The profile explains the difference without assigning those addresses to this function. See the [SQL examples](../tools/README.md) for a list of affected entries.

## How names and locations are assigned

- **Confirmed** means an editor checked a specific role against a grade A function, entry or virtual-method record at the exact start. A preferred name is our description. The program's original source symbol is unknown.
- **Partial** means a grade A or B result is placed within the range, with no approved entry name. A caller, hook, read or branch can establish one useful property without explaining the whole function.
- **Unknown** covers every other entry, including some with candidate notes, rejected hypotheses or a review location only. The [totals](../validation/coverage.json) count each start once.

Check the location role as well as the record type. `function` preserves a whole-function association. `entry` marks an identified start, `entry_in_range` a source entry inside another listed range, and `block` an internal block. `hook` marks an interception site. `virtual` identifies a method reached through dispatch. A table or pointer to a method has its own data address. `read` and `write` mark accesses. `overlay` identifies added code. A review site, historical pointer or unresolved alias carries no entry-level authority. For runtime objects the [base and lifetime](../objects/README.md) matter more than a number from one session.

A range match says where a record was placed. It cannot establish that the recorded path executes in every build. The purpose of 22,548 entries remains unknown.

Five earlier names remain on hold after the [operation review](../research/operations/README.md). [Naming notes](name-review.tsv) explain why. For example, the entry at `0x00AEEBC0` attracts many callers, yet the indexed span holds only one word. The caller count cannot tell us whether this was a separate source-level function.

## Calls and cross-references

The [stock walk](stock-audit.json) and [transfer decisions](flow-review.tsv) record a second interpretation with evidence for the changes. The following counts describe the original index. Preserve the two sources separately.

The source called 215,176 transfer rows “calls”. They include 17,549 conditional branches. The original `direct_call_count`, `distinct_callee_count` and `direct_caller_count` preserve that broad definition. The three extra inventory counts (`call_sites`, `callees` and `callers`) restrict the original labels to `link`, `link_if` and `exchange`. Use the separate call tables or the SQLite `call_site` view when you need a checked target.

| Selection | Rows | What is included |
| --- | ---: | --- |
| `--links references` | 726,237 | Calls, conditional branches, jumps and other recorded references. These include original disagreements. |
| Original call candidates | 197,627 | Direct links, conditional links and exchanges with a recorded target |
| `--links calls` | 197,424 | Targets that agree with the static transfer check. Eight have no pair of owners. |
| `caller_pair` | 99,658 | Distinct ordered pairs from 197,416 sites with both endpoints. Repeated sites between the same functions count once. |
| `--links pending` | 295 | 203 call candidates and 92 conditional branches with a different or ambiguous target |

A separate 17,457 conditional branch targets agree. Of 726 rows requiring additional review, 431 are resolved by the Thumb check. Of the 295 remaining transfers, 270 are ambiguous and 25 disagree. The conditional-branch and call totals cover different subsets. We preserve disputed rows in the reference table and leave them out of matched calls.

For a concrete disagreement, look up `--xref 402568` and `--xref 402582`. Both recorded `0x0086678A`, while the local check yielded `0x0086678C`. See [AI action selection](../research/monsters/scripts-actions.md). A verified target proves the static edge only. Actual dispatch through a function pointer, a virtual call or a particular conditional branch needs separate evidence.

[Rebuild and compare the index](../tools/README.md) · [Read the evidence rules](../validation/README.md) · [Check outstanding issues](../../docs/research-gaps.md)
