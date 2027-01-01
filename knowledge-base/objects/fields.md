# Decide whether two fields describe the same storage

Start with one [structure ID](registry.tsv), the build and the point in the object's life. The ID names a view from a particular study. Several views may describe one object. One view may cover only a few members. A measured size belongs to the [record or prefix named in its row](extents.tsv).

## Work through an example

Suppose terrain works on one release and sometimes skips an edit on another.

1. Look up `QNF031` in the [quest manager study](../research/quests/state.md). The native current quest word sits at +0xAD4C in Japan and +0xAD50 in both Western builds. Follow its setter J12-14064 and its readers.
2. Look up `QNF032`. A separate signed counter moves from +0xAD48 to +0xAD4C. A change to that halfword does not change the current quest ID.
3. Look up `MF228`. The [released callback](../research/quests/terrain-policy.md) still uses +0xAD4C in all three regions. The profile evidence describes that program, including its error.
4. Compare the active manager and selected member in the same call. Hold the stage fixed and choose different values for the ID and counter. A matching member can hide the problem. The regression test covers absence, disagreement, repeated edits and restore.

A second example is `QuestResult +4`. QF260 and QNF046 use a similar label with different bases and widths. The [view comparison](../fields/views.tsv) keeps them separate. For a genuine clarification, compare the unresolved QF377 with [EXF003](../research/extensions/guild-editor.md).

## What the index records

| File or column | Use |
| --- | --- |
| [Structure registry](registry.tsv) | Pick a series, owner and coordinate. A location can be relative to a register, a stack frame, an object, a file or a nested record. |
| `lifetime` | A historical description where one is available. Check the [original scope](layouts.tsv) before relying on it. |
| `before_use` and `example` | [Review advice](recheck.tsv) and an example claim on this view. These are checks to perform. They provide no measured duration or safe retention period. |
| [Field cards](../fields/registry/01.tsv) | Each numeric shard uses the same columns. `id` joins the evidence index. Keep the original expression beside its normalized offset. A blank scalar leaves the expression unresolved. |
| `bytes`, `storage`, `mask`, `known_values` | Widths can describe a single element or a whole fixed span, as stated in the type. See [additional measurements](../fields/widths.tsv). A mask says which bits the cited operation tests. Remaining bits can be live. |
| `jpn`, `usa`, `eur` | Region-specific displacements for this claim. An empty cell or U leaves the location open. Check the version, including the difference between a native object and an extension. |
| [Access details](../fields/registry/links.tsv) | Read every TSV in `link_pages` from [the summary](../fields/registry/summary.json) in order, skipping each header. Join by `id`. `record` identifies the access evidence. A site can be a function entry, an internal block, or a hook. `position` states how it relates to the Japanese index. A blank native ID can still have a Western address. |
| `readers`, `writers` | Shortcuts for explicit directional relations. An address after an @ sign narrows the scope. Consult the linked study for the actual operation. Generic access, a historical listing and format context stay separate. |
| [Scope and totals](../fields/registry/summary.json) | Count claims independently of addresses. A fixed-size array contributes one claim. A different study may describe the same storage differently. |

A `claim` carries the source grade. A `bound` documents a span. The separate `write` category records a proven store base. `contract` and `context` preserve other observations. A `collision` has an unproven base and a `rejected` store belongs to a different object. Neither gets an owner from a coincident displacement.

The [comparisons](../fields/views.tsv) distinguish identical storage in a stated scope, a clarification, nesting, overlap, a conditional relationship and separate origins. A match never transfers a grade, lifetime or offset automatically. Check the load width, pointer chain, alignment, current occupant, game version and any discriminator before treating two views as one. A packed or unaligned field still needs a bounded access. Preserve bytes outside the field on a write.

## Query a saved database

Use the [database instructions](../tools/README.md#keep-a-local-sqlite-copy). SQLite stores the normalized offsets, sizes and masks as integers. The original spelling remains available in `expression`. Choose a region on both sides when following a local site.

```sql
SELECT c.id, c.structure, c.name, c.bytes, r.region, r.offset,
       u.relation, u.record, u.native_id, u.site, u.position
FROM field_region r
JOIN field_card c ON c.id = r.id
LEFT JOIN field_use u ON u.id = c.id AND u.region = r.region
                       AND u.relation IN ('read','write')
WHERE r.region = 'usa' AND r.offset = 0xAD4C
ORDER BY c.structure, c.id, u.site;
```

To inspect historical and current claims about the same topic, search comparisons in both directions. A missing edge says the pair has no reviewed comparison here.

```sql
SELECT src, dst, relation, scope FROM field_comparison
WHERE src = 'QF377' OR dst = 'QF377';
```

Regenerate and check the projections from the checkout root. The first command checks identical output. The second exercises the query joins with synthetic and public data.

```sh
python -B knowledge-base/tools/structure_index.py
python -B -m unittest discover -s tests -p test_structure_index.py
```

[Hunter](hunter.md) · [Monster](monster.md) · [Equipment](equipment.md) · [Resources and mod formats](../formats/README.md)
