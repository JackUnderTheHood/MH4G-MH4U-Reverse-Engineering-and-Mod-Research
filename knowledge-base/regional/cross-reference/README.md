# MH4G and MH4U function cross-reference

[Browse 3,399 Japanese roles](named.md) · [Read 3,398 reviewed mappings](confirmed.md) · [See the counts and file digests](summary.json) · [Compare hooks and field offsets](../README.md)

Use this table to look up a **function start** in Japan, the USA or Europe. Every row belongs to one of the 26,246 Japanese [inventory records](../../functions/README.md). A search can start from any of the three addresses. For Western starts without a Japanese row, use the [independent regional surveys](../reach/README.md).

## Try one address

The damage accumulator has Japanese ID `J12-16091`. A US developer who finds `0x0092FD6C` can look it up from the repository root with CPython 3.12.

```sh
python -B knowledge-base/query.py --cross-reference --region usa --address 0x0092FD6C --details
python -B knowledge-base/query.py --cross-reference --region eur --address 0x0092FDA4 --json
python -B knowledge-base/query.py --cross-reference --id J12-16091
python -B knowledge-base/query.py --id LF067 --details
```

| Stable ID | JPN v1.2 | USA | EUR | Mapping | Japanese role |
| --- | --- | --- | --- | --- | --- |
| J12-16091 | `0x00919598` | `0x0092FD6C` | `0x0092FDA4` | A | Accumulate a signed damage amount by mode |
| J12-19070 | `0x00ADE53C` | `0x00AF55A4` | `0x00AF55F4` | C | Construct the game main service with its resident clock |
| J12-20016 | `0x00B5C050` | — | — | U | Unknown |

The first entry can accumulate several hits before HP changes. Look up the study before interpreting a value as final damage. The second entry has a matched jump and an exact US reference. The European interval list leaves a gap there. The third entry has conflicting candidates, so both Western cells stay empty.

The default address region is Japan. `--cross-reference` requires an exact start for an address search. For an instruction inside a function, use the [regular address search](../../tools/README.md). A hook, field offset or nearby caller needs its own evidence.

## Read the grades

| Grade | Rows | With a Japanese role | What the comparison supports |
| --- | ---: | ---: | --- |
| A · Reviewed | 3,398 | 3,392 | Earlier studies, controlled replays and reviewed port paths identify the three starts. The comparison recovers each triple. |
| B · Strong inference | 18,489 | 0 | Multiple static clues agree. The US main list identifies an ARM start and the European interval agrees. |
| C · Candidate | 3,522 | 4 | Both addresses are available, with weaker evidence, a reference gap or an instruction mode that needs review. |
| U · Open | 837 | 3 | At least one part of the three-way match is missing, disputed or outside the comparison. |
| **Total** | **26,246** | **3,399** | **25,409** rows have addresses in all three builds. |

The **96.81%** figure measures how often the comparison produced two Western addresses. Accuracy on previously unreviewed entries remains unknown. The 3,398 reviewed matches have [3,415 supporting records](../entries.tsv). The 86 original triples and the first 87 [regional reviews](../../research/regions/ports.md) remain included. Later checks include controlled [entry experiments](../experiments.tsv) and [type paths](../../research/type_catalog/README.md). The reviews use selected research targets. See [every named case](../named-review.tsv) for the previous and current grades.

Grades describe **entry correspondence**. The [name register](../../functions/names.tsv) describes the Japanese role and its own evidence. For example, `J12-22498` has a reviewed mapping and an open role. A candidate with a known Japanese role still needs independent confirmation in each target. No grade by itself establishes a function end, calling convention, field layout, hook location or behavior during play.

## Browse or export

The leading number in each filename is the numeric part of the first Japanese ID. Open the matching range or use the search tool.

| Japanese IDs | Japanese IDs | Japanese IDs | Japanese IDs |
| --- | --- | --- | --- |
| [00001–03500](00001-03500.tsv) | [03501–07000](03501-07000.tsv) | [07001–10500](07001-10500.tsv) | [10501–14000](10501-14000.tsv) |
| [14001–17500](14001-17500.tsv) | [17501–21000](17501-21000.tsv) | [21001–24500](21001-24500.tsv) | [24501–26246](24501-26246.tsv) |

```sh
python -B knowledge-base/query.py --cross-reference --grade A --limit 100
python -B knowledge-base/query.py --cross-reference --search "resident clock" --grade C --details
python -B knowledge-base/query.py --cross-reference --id FUN_00919598 --json
python -B knowledge-base/tools/compare_entries.py --html ../functions.html --combined ../functions.tsv
```

The last command creates a self-contained offline page and a single TSV from the checked-in text. Each output needs a new filename outside the checkout. Either option works alone. Open the HTML in a browser, choose a grade or region, and select an entry to see its evidence. Click an address in the details to copy it. Only the reference links take you online.

## How the comparison works

1. Check all three code images against [the target register](../../../catalog/targets.json) and [the reference profiles](sources.json). Compare only initialized code. The [framework study](../../research/adapter/native-framework.md) documents the Japanese layout.
2. Search each Western image independently. Compare four-byte words while masking the displacement in words shaped like ARM branches. This is a search heuristic. Data, short routines, Thumb code and repeated compiler output can look alike. Compare at most 512 bytes from a listed start, bounded by the Japanese record and the code segments.
3. Keep traceable clues from the [matching program](../../tools/entry_match.py). Compare call destinations and read-only pointer tables against a fixed set of earlier matches. Remove conflicting or repeated anchors before extending the comparison. Address order can reject an isolated reversal. It cannot fill a missing entry.
4. Check the proposed US start against MH4UltimateDC. Where an interval applies, compare the measured European address with the interval prediction. Reject disagreement. Never extend a shift through a gap or apply it to another function without checking the interval.
5. Recreate the [independent path surveys](../reach/README.md). Join the observations after the first search. Require the main ARM reference and the European interval for any newly filled pair. Preserve existing conflicts and check again for repeated starts or isolated reversals.
6. Only then compare with reviewed entries. A mismatch with any of the 3,398 reviewed triples stops the build. The remaining candidates stay separate from the reviewed SQLite view.

| Value in `basis` | How to read the evidence |
| --- | --- |
| `prefix` | The same normalized start occurs once in each comparison, with at least 24 bytes and four ordinary words. |
| `context` | A 40-byte window around an original direct call is unique in each image. Decoding each call gives the proposed destinations. |
| `caller` | A matched calling function contains the direct call at the same relative position within the matching start. |
| `callee` | A repeated opening can be distinguished by its calls to already matched entries. |
| `sequence` | At least two distinct known destinations occur at the same call positions. At least three quarters of the compared words agree. |
| `slot` | Two distinct known pointers surround a slot in read-only data. The sequence of slot types between those anchors is unique in each image. |
| `jump` | A matched function ends a path with an unconditional branch to the proposed entry. The preceding 24 bytes and at least 12 of the first 16 target words agree after normalization. This is tracked separately from calls. |
| `reach` | Independent local paths and additional callers, callees, jumps or slot evidence support the triple. |
| `windows` | Ordered, individually distinctive stretches support a candidate. The stretches alone cannot raise its grade to B. |
| `sites` | At least two independent port locations have single surveyed starts and ordered window support. Check for a separate review before treating a start as confirmed. |

Grade B requires at least 16 matching bytes on both sides and the reference checks in the grade table. A reach witness can qualify with its own external evidence as defined in [the comparison](../../tools/regional_evidence.py). Otherwise a matching prefix or callee needs a caller or a pointer slot as support. Two distinct callers also qualify, as does one caller plus a slot. Two observations of a single call count as one caller. An entry supported only by a unique prefix stays at C, even if it matches for hundreds of bytes.

For U, 813 rows lack a complete pair, five have conflicting evidence and five fail the order check. The [inventory](../../functions/README.md) also preserves 13 starts outside initialized Japanese code and one reversed range. All 14 remain searchable.

## Trace a row

- `id`, `alias`, `jpn` and `role` preserve the Japanese identity and any reviewed role. `usa` and `eur` are measured virtual addresses. An empty cell becomes SQL or JSON `null`.
- `authority` gives the earlier mapping records for grade A. `basis` joins comparison methods with a plus sign or records the reason a pair was withheld. `prefix_usa` and `prefix_eur` count normalized bytes. `callers` counts distinct Japanese callers used as witnesses.
- `incoming_xref`, `outgoing_xref` and `jump_xref` each identify one original reference of that type. `jpn_slot` gives a Japanese read-only pointer location. The [query guide](../../tools/README.md) explains how to inspect the original records.
- `dc_table`, `dc_mode` and `dc_line` identify the US reference list, instruction set and physical line. `dc_eur_line` points to the interval. `dc_symbol_line` links to a label at the same US address. A label can describe a different aspect of a routine. It does not change the Japanese name.

```sh
python -B knowledge-base/query.py --cross-reference --id J12-19070 --details
python -B knowledge-base/query.py --xref 663039
```

## Western reference and reproducibility

We used [CompaLarios18/MH4UltimateDC at revision 6825147](https://github.com/CompaLarios18/MH4UltimateDC/tree/68251476c441ef0c716967b8345f1b89988dc3c8). Our project calls both Western updates v1.1. The same two program images appear as **USA v1.3.0** and **EUR v1.1.0** in the upstream [version profiles](https://github.com/CompaLarios18/MH4UltimateDC/blob/68251476c441ef0c716967b8345f1b89988dc3c8/config/versions.json). Compare program IDs, code sizes and digests in [sources.json](sources.json) when names differ.

| Reference | What we could check |
| --- | --- |
| [US main list](https://github.com/CompaLarios18/MH4UltimateDC/blob/68251476c441ef0c716967b8345f1b89988dc3c8/config/functions.tsv) | Of 31,409 rows, two lie outside initialized US code. 25,298 proposed starts appear in this list. |
| [Additional US entries](https://github.com/CompaLarios18/MH4UltimateDC/blob/68251476c441ef0c716967b8345f1b89988dc3c8/config/extra_entries.txt) | Three proposed starts appear in the 597 additional entries. A further 108 appear in neither list. |
| [European shifts](https://github.com/CompaLarios18/MH4UltimateDC/blob/68251476c441ef0c716967b8345f1b89988dc3c8/config/shifts/eur_v110.txt) | The 75 intervals agree with 25,385 proposed addresses. The other 24 fall in gaps. |
| [US symbols](https://github.com/CompaLarios18/MH4UltimateDC/blob/68251476c441ef0c716967b8345f1b89988dc3c8/config/symbols.txt) | 115 US starts have direct links to upstream labels. |

Both a listed US address and an agreeing interval exist for **25,278** rows. Of 96 starts marked Thumb in the reference, 95 remain at C. The [startup study](../../research/type_catalog/startup.md) supports J12-00058 independently. Upstream lists and game files stay outside this checkout. The public tables contain comparison results, provenance and line references.

```sh
python -B knowledge-base/tools/compare_entries.py
python -B -m unittest discover -s tests -p "test_function_cross_reference.py"
```

These commands check the text, counts, witnesses, search behavior and reading lists without any game data. To repeat the full comparison offline, supply the [private input configuration](../../tools/README.md#compare-private-originals) and the five original reference files under their pinned paths in a separate directory.

```sh
python -B knowledge-base/tools/compare_entries.py --config ../local.json --dc-root ../MH4UltimateDC
```

The default comparison requires byte-for-byte agreement. Add `--out ../comparison` to write a separate result into a new folder. Review every disagreement before changing a maintained record. Use a fresh [SQLite index](../../tools/README.md#keep-a-local-sqlite-copy) after a change.
