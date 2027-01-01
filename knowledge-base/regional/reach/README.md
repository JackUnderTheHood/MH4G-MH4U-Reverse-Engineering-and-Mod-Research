# Independent regional traces

Start with the [entry cross-reference](../cross-reference/README.md) for named functions. Use these tables for evidence around a candidate, for non-unique results and for starts outside the Japanese inventory. A trace contains the positions reached by the stated static walk. It is neither a contiguous disassembly nor a guarantee of a complete function.

## What to join

| Files | SQLite table | How to read a row |
| --- | --- | --- |
| `../structure/{region}-*.tsv` | `regional_structure` | One proposed start and instruction mode from that program alone. Flags distinguish the image start, a frame, a linked target and a pointer run. |
| `groups-*.tsv` | `regional_family` | Same region, start and mode. The family denotes a strict normalized trace. Join all its members, even if a region has zero or several. |
| `signals-*.tsv` | `regional_signal` | A possible triple of A32 starts, including alternatives. Look at `shape`, `choices`, `issues` and `opposed` before using the counts. |
| `windows-*.tsv` | `regional_window` | Ordered or rearranged stretches in all three traces. Several rows can share a start. |
| `sites-*.tsv` | `regional_hook_path` | Every surveyed A32 path to a recorded regional hook. `paths` gives the number for that site and region. |
| [Review of the named entries](../named-review.tsv) | Join by ID with `function_cross_reference` | Prior grade, new grade, trace summary and remaining limits. |
| [Totals and receipts](totals.json) | | File counts and digests of the four generated series. |

In SQLite addresses are integers. Use `region` and `mode` with a local start. The family key is scoped to this generation. A Japanese function ID survives a regeneration. A family number might change.

```sql
SELECT a.region, printf('0x%08X',a.start) AS address, a.mode, a.evidence, f.family
FROM regional_structure a JOIN regional_family f USING(region,start,mode)
WHERE f.family IN (SELECT family FROM regional_family WHERE region='usa' AND start=0x00A48AE4)
ORDER BY a.region,a.start;

SELECT h.region, h.hook, h.start, h.pc, h.displacement, h.paths
FROM regional_hook_path h WHERE h.pc=0x00A051D4 AND h.region='jpn';
```

## How discovery works

1. Verify each update digest. In that program only, walk A32 frame candidates and direct targets. Follow mode changes into Thumb. Search for additional Thumb frames near confirmed interworking, respecting already observed instruction boundaries. Admit pointer runs with at least three surveyed heads and two distinct destinations. An array of pointers is insufficient to declare a vtable.
2. From each start visit local branches, bound-checked switch arms and call fall-through. Stop at returns and unresolved PC writes. Separate jumps into linked or table entries. A frame inside the trace alone does not end a path. Normalize external branch destinations and PC-relative word loads. Keep position, mode, registers, internal branches, switch layout and the local block structure. A strict comparison also retains literal classes, scalar values and matching printable labels. Pointer classes are hypotheses. Their numerical values can change between builds.
3. Freeze anchors with a unique strict trace in all three surveys, at least ten visited instructions and no flagged decoding issue. At corresponding call positions check the target triples. Also compare the outgoing calls, jumps, adjacent independently identified table targets and shared literal users. A trace cannot vote for its own link. Neighbors provide context only. The anchor set is frozen before those votes. No table of historical entry pairs, port labels, DC location or numerical address delta participates in this search.
4. Separately search eight-instruction stretches. In each local A32 trace, select deterministic minima over seven consecutive overlapping windows. Short traces use every available window. Count a sampled window only if it occurs once per program among sampled traces and its normalized contents agree in all three. A window follows **visited addresses in sorted order**. It may cross a hole or a block boundary. It is unsuitable as a patch signature.
5. Compare those results with individual hook sites and the earlier search. A site with several reachable starts remains visible in every such path. Verify actual starts against the pinned US reference and its applicable European interval. Preserve conflicts, unfilled gaps and the prior boundary caveats. See [the port study](../../research/regions/ports.md) for the additional checks used at reviewed starts.

## Reading the evidence

* `groups` includes every surveyed head. The low and high addresses describe the outermost visited instruction starts, not exclusive ends. `issues` counts detected decoding or continuity problems. Zero cannot rule out all missing paths.
* `shape` is strict, body with relaxed literal checking, or different. `instructions` and `blocks` use the minimum of the three counts. `independent` marks a frozen anchor. `choices` counts independent shape, slot and incoming proposals for the Japanese start. It excludes the separate window search.
* `callers` and `jumps_in` count distinct anchored source starts. `one_caller` can also be a jumping source. `callees` and `jumps_out` require matching bodies and anchored destinations. `opposed` counts contrary destinations at corresponding positions where that test is possible. A zero on a changed body supplies no supporting evidence. `table` counts uniquely flanked slots. Literal counts give scalar, printable label, possible global and other pointer occurrences. Shared pointers require a separate anchor user. No literal text is distributed.
* `min_coverage` uses per mille, rounded down, after merging overlap within each trace. First positions are zero-based ordinals in the visited sequence. `ordered` tests whether all matched positions increase in both Western traces when sorted by Japanese position. `alternatives` counts the largest number of additional window triples touching any of the three starts. These relationships allow repeated, split or merged code to remain visible without forcing an identity.
* Same at a port means exactly one local trace per region and identical normalized operation at the hook. Check register setup, incoming branches and overwritten behavior separately. Missing records indicate incomplete regional coverage. A numerical offset is in bytes from that trace's own start.

The [structural totals](totals.json) cover 105,453 starts, including 319 Thumb starts per build. Of 33,862 strict families, 26,097 appear exactly once per region, 1,090 repeat somewhere and 3,772 lack a matching Japanese trace. These sets can overlap. Localization, splitting, inlining, data references or an incomplete survey can all change the shape. A family without a Japanese member does not establish a region-exclusive game feature.

## Verify offline

```sh
python -B knowledge-base/tools/regional_evidence.py
python -B knowledge-base/tools/regional_evidence.py --config PRIVATE-LOCAL-CONFIG
```

The first checks the shipped observations. The second recreates them from the three stock programs using only the standard library. It compares every generated byte. The [entry generator](../cross-reference/README.md) also performs this check. Use a desktop with enough memory for three program surveys. No stock bytes, decoded instruction streams, literal contents or per-function code fingerprints are exported.
