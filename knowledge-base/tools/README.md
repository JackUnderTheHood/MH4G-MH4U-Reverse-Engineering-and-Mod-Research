# Search and rebuild the research index

For the v1.3.0 component review use --trace --stage Q23, --stage Q24 --type hook, --stage Q25 or --feature case.linked-looks. A scoped site in the findings table can belong to an earlier function with an unknown role. Use --id AF317 --details for the material gate. Rebuild older caches before using the new IDs.

Run these commands from the root of the source repository with CPython 3.12 and its standard SQLite library. The text files are the maintained sources. For one query, the tool builds a temporary index in memory. For repeated work, [create a saved copy](#keep-a-local-sqlite-copy).

## Start with a question

| What you know | Useful arguments after `python -B knowledge-base/query.py` |
| --- | --- |
| An address inside a function | `--address 0x00BD1BA8 --details` |
| A native ID or an original alias | `--id J12-16091 --direction in` or `--id FUN_00919598` |
| A Japanese address that may have a port | `--address 0x00919598 --links none --json` |
| A function start in any region | `--cross-reference --region eur --address 0x0092FDA4 --details` |
| An inferred pair or a reviewed entry | `--cross-reference --id J12-19070` or `--cross-reference --grade A` |
| A Western site | `--region usa --address 0x0092FD6C` |
| A field offset | `--offset +0x34C --object PlayerBody --details` |
| An object or file layout | `--object GuildQuestJournal` or `--type extent --object EquipmentRecord` |
| A mechanic | `--mechanic "Charge Blade Guard Point" --type study --limit 100` |
| A component | `--component 04 --native` or `--component damage --type field` |
| A QoL identifier | `--stage Q18 --type study` or `--stage Q22 --type hook --limit 31` |
| An original project | `--project gp-effects --type report` |
| An unresolved subject | `--system 10 --grade U --details` |
| A kind of evidence | `--method HW --series life` or `--method AZ --type experiment` |
| A rejected claim | `--id XF074 --details` or `--type former --search digest` |
| A paper or source ID | `--id study.ring.audio --details` or `--evidence QS002 --details` |

The [system list](../research/systems.md) gives subject numbers. Use `--list` followed by `systems`, `components`, `methods`, `types`, `series`, `tags`, `projects`, `roles`, `objects` or `stages` to discover the other keys.

An exact owner name takes precedence over a longer name ending in the same letters. For example, `--type extent --object "quest row"` keeps quest rows separate from sound request rows. You can still search by a partial name when there is no exact owner. In a case search, `GP ring` selects `case.gp-ring` before a wider word search.

### Read the output

- **Addresses and offsets are hexadecimal.** The default address domain is JPN. For USA or EUR, the tool looks up the supplied address in that region's records. It never applies a fixed regional shift.
- **Exact matches** are separate from other records in the same JPN function and from linked records. `--details` adds the evidence, limitations and neighbors. Use `--json` when you need the underlying fields and relationship directions.
- **Address filters** apply to exact matches and the separate list of records elsewhere in the same JPN function. Try `--address 0x00BD1BA8 --type hook --links none`. No hook sits on this comparison. Four hook records describe other locations in its function. Lower-level graph edges and linked evidence give context and carry their own labels. Use `--xref` alone to read one reference.
- **Paging** starts at zero. `--limit 30 --skip 30` shows the second page of up to 30 records. Use `--related-skip` for neighbors of the current page. The default limit is 12 and the maximum is 1,000 per list.
- **Native mode** returns one row per JPN function. Try `--native --status partial` or `--native --tag high_fan_in`. Component, stage, project and method filters use the placements with research attached. They do not classify every unknown function.
- **References** require one address, native ID or reference number. `--links calls` follows checked targets, `--links pending` shows unmatched call candidates and conditional branches, and `--links references` includes jumps and other original references. Use `--direction in` or `--direction out` to restrict the graph. For a native ID the graph covers its range. For an explicit address, calls use its owner, while references and pending rows use the exact site or target. `--xref 402568` shows one original row. `--links none` omits the graph.
- **Search** uses all supplied words in any order. `--search` includes study text and structured records. The full text of private documents is unavailable. `--type study` selects the English articles. `--type report` selects digest records, which also include notes and procedures. `--series` filters by the article folder. `--project` follows source identities across series.
- **Original catalogs** are still available through `--kind functions`, `--kind fields` and the other original table names. Without integrated filters, `--grade`, `--text`, `--id mh4.fn.…` and `--evidence EV-…` preserve the original search behavior. Use `--details` or `--db` to include the expanded catalog. `--type field`, `--type function` and `--type object` include the corresponding original tables.

## Compare function starts

Use the [function table](../regional/cross-reference/README.md) for exact JPN, USA and EUR entry addresses. An address defaults to Japan. A US or European filter omits entries without an address in that region. A Japanese ID or alias works across all three versions. Search words can refer to the role, alias, ID, method or mapping authority. Grade A has reviewed evidence, B is a strong inference, C is a candidate and U stays open. These grades apply only to the entry match.

For a quick lookup, the cross-reference mode reads only its table into memory. Add `--details` for witnesses and links to the reference revision. The [offline viewer](../regional/cross-reference/README.md#browse-or-export) provides the same comparison in a browser.

## Keep a local SQLite copy

Choose a fresh filename in an existing directory outside this checkout. These examples assume the parent is a private workspace.

```sh
python -B knowledge-base/query.py --check --json
python -B knowledge-base/query.py --build-db ../mh4-research.sqlite
python -B knowledge-base/query.py --db ../mh4-research.sqlite --id J12-16091 --links calls
python -B knowledge-base/query.py --db ../mh4-research.sqlite --stage Q22 --grade U --json
```

Schema 16 keeps the complete `function_cross_reference` table separate from the 3,398 reviewed mappings in `regions`. The [case guide](../development/README.md) explains how to trace fields, hooks, resources and implementations in both directions. Use `--native-type sQuest` for the exact class, its slots and the evidence for each region. Rebuild earlier caches in a fresh location. The builder refuses to overwrite a file. Opening a saved database checks a fingerprint of the knowledge base and the schema version. After an edit, choose a fresh filename. Keep the database local and use only a trusted copy you built yourself.

The `native`, `record`, `tag`, `relation`, `layout`, `placement` and `xref` tables hold the index. Addresses are integers. The following queries work with a local SQLite client.

```sql
SELECT id, name, jpn, usa, eur, authority FROM regions
WHERE id = 'J12-16091';

SELECT id, jpn, usa, eur, grade, basis, role FROM function_cross_reference
WHERE usa = 0x0092FD6C;

SELECT id, indexed_rows, data_markers, listing_only, after_end, first_db_delta
FROM listing_profile
WHERE first_db_delta > 0 OR first_db_delta IS NULL ORDER BY id;

SELECT src, dst, sites FROM caller_pair
WHERE dst = 'J12-16091' ORDER BY sites DESC, src;

SELECT id, owner, storage, relation, target, region, native_id
FROM field_relation WHERE offset = 0x34c AND owner = 'PlayerBody';

SELECT src, dst, kind FROM relation
WHERE src = 'XF074' OR dst = 'XF074';
```

The [listing profile](../functions/README.md#what-does-the-instruction-count-measure) uses SQL `NULL` for an unknown first location. The same data is under `listing` in each native JSON result. Other views include `native_research`, `role_evidence`, `scoped_fields`, `field_port`, `regional_locations`, `call_site` and `ai_reason_call`. For [AI edge review](../data-tables/README.md), join `ai_review` and `xref` on the original reference number. An empty result may reflect missing evidence or a different base.

## Check text without a game

```sh
python -B knowledge-base/tools/native_index.py
python -B knowledge-base/tools/verify_listing.py
python -B knowledge-base/tools/review_transfers.py
python -B knowledge-base/tools/verify_queue.py
python -B knowledge-base/tools/verify_ports.py
python -B knowledge-base/tools/compare_life.py
python -B knowledge-base/tools/compare_entries.py
python -B knowledge-base/tools/derive.py
python -B -m unittest discover -s tests -p "test_research_index.py"
```

The [full check](../query.py) runs the index, transfer, regional, source and relationship checks and rebuilds the graph in memory. The Life arithmetic and the private image comparisons below are separate checks. Use `derive.py --output ../research-comparison` to write fresh call counts, entry mappings, function links and coverage for review. A new folder is required.

## Compare private originals

These commands are optional. Replace the quoted filenames with the files identified in [structure.json](../functions/structure.json) and the [target list](../../catalog/targets.json). Use clean offline copies of SQLite files. The default commands read the inputs and compare the output with the checked-in records.

```sh
python -B knowledge-base/tools/native_index.py --database "mh4g_code_full.sqlite" --listing "mh4g_code.bin.txt" --historical "full_function_inventory.sqlite" --tsv "full_function_inventory.tsv"
python -B knowledge-base/tools/verify_listing.py --database "mh4g_code_full.sqlite" --listing "mh4g_code.bin.txt"
python -B knowledge-base/tools/review_transfers.py --database "mh4g_code_full.sqlite" --image "jpn.bin"
python -B knowledge-base/tools/verify_queue.py --archive "original-knowledge-base" --database "mh4g_code_full.sqlite" --image "jpn.bin"
python -B knowledge-base/tools/verify_ports.py --config "local.json" --release "official-1.2.8" --guild "guild-study" --outfits "outfit-study"
```

- [Listing comparison](verify_listing.py) checks every original header, line number, indexed address and owner. The public check validates the counts and exceptions. With both private inputs, use `--out` and a new external directory to regenerate the two [coverage files](../functions/listing-review.json). It writes no program bytes or disassembly.
- [Native reconstruction](native_index.py) checks the listing's byte count and digest. It reconstructs the rows from the full database, compares the historical tables and uses the reviewed legacy links. Add `--out` with a new external folder to export the reconstructed files. Check that folder with `--folder` in a separate invocation.
- [Transfer review](review_transfers.py) compares static branch targets against the identified image. [Queue review](verify_queue.py) revisits ten historical packets. It reports the known digest discrepancy even when all source rows agree.
- [Port review](verify_ports.py) reads the three absolute `code` paths from the [local build configuration](../../docs/rebuilding.md). The release folder must contain `manifest-azahar.json`, `manifest-luma.json` and their archives. The two study folders each supply `evidence/az` and `evidence/lm` with region-specific site records. Transfer and port tools also accept `--out` for a new external directory.
- [Fixture recovery](recover_exports.py) accepts `--exports` for the retained editor exports and `--store` for the offline archive store. With `--out` it reconstructs the historical fixtures in a separate private folder. The [test manifest](../../terrain/editor/tests/exports.json) pins all 54 expected hashes. Keep the restored files private.
- [Life comparison](compare_life.py) verifies source identities and uses ordinary host arithmetic. It cannot say whether an input reaches the native call site during play.

See [evidence and maintenance](../validation/README.md) before changing a grade or a public digest.
