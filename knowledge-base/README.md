# MH4G / MH4U reverse-engineering knowledge base

**Reusing this research** · The [project license](../LICENSE.txt) covers original notes and the original selection and arrangement of data where protected. If you redistribute covered work, follow the [attribution and free distribution requirements](../README.md#license). Unprotected facts, ideas and individual addresses remain free to use. [Third-party sources](../THIRD_PARTY_NOTICES.md) keep their own terms.

[Hunter storage](../qol/storage/README.md) · [Linked appearances](research/appearance/linked-sets.md) · [Cases and tests](development/README.md)

Use this index to find out what earlier research established, what it ruled out and what still needs a test. The notes cover MH4G JPN v1.2 and the parts of MH4U USA and EUR v1.1 that were checked separately.

**Start with a question.** If a hit showed a higher number than the HP the monster lost, read [Damage resolution](topics/damage-resolution.md). To find which records support a mod, use the [component list](topics/component-bridges.md). For a claim that later turned out to be wrong, see [Open research](topics/open-research.md).

[Phase 3 results](../docs/phase3-migration.md) · [Development cases](development/README.md) · [Format directory](formats/README.md) · [Open evidence](../docs/phase3-gaps.md)

## Start with a research question

| Question | Best starting point |
| --- | --- |
| What runs at an address? | [26,246 JPN entries](functions/README.md), [preferred names](functions/names.tsv) and [call targets](functions/references/) |
| Which object owns an offset? | [Object and field guide](objects/README.md), [bounded layouts](objects/extents.tsv) and [field access](fields/study-access.tsv) |
| What does this mechanism depend on? | [25 subjects](research/systems.md), [505 English studies](research/README.md) and [cross-project links](research/connections.tsv) |
| Where is the same function in another region? | [Function cross-reference](regional/cross-reference/README.md), [3,399 Japanese roles](regional/cross-reference/named.md) and [3,398 reviewed mappings](regional/cross-reference/confirmed.md) |
| Is this a western port or an untested guess? | [Regional evidence](regional/README.md), [entry pairs](regional/entries.tsv) and [hooks](regional/hook-map.tsv) |
| How do I read a game file? | [Table register](data-tables/README.md), [resource formats](research/resources/README.md) and [map formats](research/maps/formats.md) |
| What was verified and what changed? | [Evidence methods](validation/README.md), [corrections](research/corrections.tsv), [migration report](../docs/research-migration.md) and [open questions](../docs/research-gaps.md) |

Use the [query guide](tools/README.md) for more examples, SQL views and offline reconstruction. The database can be rebuilt from the checked-in text with CPython 3.12.

```sh
python -B knowledge-base/query.py --address 0x00BD1BA8 --details
python -B knowledge-base/query.py --object PlayerBody --offset +0x34C
python -B knowledge-base/query.py --stage Q22 --type hook --limit 31
python -B knowledge-base/query.py --series damage --grade U
```

## Navigate by subject

| Topic | What you can look up |
| --- | --- |
| [Charge Blade](topics/charge-blade.md) | Move identity, Fast Morph GP, Charged Double Slash GP, phial events, motion-value boundaries |
| [Weapon Honing: Life](topics/honing-life.md) | Native eligibility, v6 formula, source classification, mutable timer and hardware evidence |
| [Damage resolution](topics/damage-resolution.md) | Why damage from an attack and actual HP loss can differ |
| [HUD and rendering](topics/rendering.md) | Native display, CPU records, resource lifetimes, clock uncertainty and animation fixtures |
| [Monster AI](topics/monster-ai.md) | Action acceptance, scripts, targets, ecology, HP and lifecycle, with October corrections |
| [Native infrastructure](topics/native-infrastructure.md) | Build identity, actor ownership, memory permissions, ABI and scheduling |
| [Open research](topics/open-research.md) | Open questions, earlier mistakes and how to check them |
| [Component bridges](topics/component-bridges.md) | Links to the repository's nine modding components, including independent research tracks |

## Original eight tables

Each table is a UTF-8 text file with tab-separated columns (TSV). Open one in a text editor or use [the Python search tool](query.py). A stable ID lets you follow the same research topic when a new region has a different address. The original reports remain in the research archive.

| Table | Records | Coverage |
| --- | ---: | --- |
| [Topics](indexes/topics.tsv) | 8 | Public navigation and claim families |
| [Functions](indexes/functions.tsv) | 159 | All curated stable function IDs, labels, original overall grade declarations and evidence references |
| [Objects](indexes/objects.tsv) | 25 | All canonical object IDs, aggregate uncertainty and linked evidence |
| [Moves](indexes/moves.tsv) | 14 | Charge Blade moves and motion-value status |
| [Events](indexes/events.tsv) | 9 | Damage-event families, associated moves and mapping scope |
| [Fields](indexes/fields.tsv) | 159 | Canonical field IDs, object identities, storage descriptors, grades and build scope |
| [Evidence](indexes/evidence.tsv) | 311 | 309 legacy evidence entries and two standalone follow-up records dated October 24 |
| [Regional aliases](indexes/regional.tsv) | 13 | Independently resolved address identities, all A within their mapping scope |

The original evidence table had 309 entries. We added two October 24 reviews as separate records. They confirm specific facts about the [Monster AI selector](topics/monster-ai.md). The wider meaning of the values is still unknown.

| Records | A | B | C | U | X | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original index | 99 | 186 | 5 | 18 | 1 | 309 |
| With both follow-ups | 101 | 186 | 5 | 18 | 1 | 311 |

The September 4 scan left every semantic label unknown. Its [structural records](functions/inventory/) keep that original state. The [current interpretation](functions/research.tsv) recognizes 3,399 entries with a documented role, 299 with partial evidence and 22,548 with unknown purpose. These counts use one identity per Japanese start address. The 159 older cards include alternative names, hooks, blocks and unresolved associations. See [how addresses were classified](functions/README.md).

## Evidence grades

| Grade | Meaning |
| --- | --- |
| A | Confirmed within a specified claim and evidence scope |
| B | Strong inference |
| C | Candidate |
| U | Unknown, including an unresolved aggregate interpretation |
| X | Disproved |

A grade applies to a specific claim. For example, we know where the damage accumulator is in all three games (A). The whole function is graded B because some arguments and target fields are still uncertain. A topic or object can remain U even when individual fields are confirmed.

Check the date, game version, method and original source before drawing a conclusion. A later report may summarize an earlier playtest. A file comparison, a static analysis, an emulator run and a test on a 3DS answer different questions.

## Offline usage

Run these examples from the repository root with CPython 3.12. Try `--id` for one record or `--evidence` to follow a source through the index. The last query lists Monster AI fields whose meaning is still unknown.

```console
python -B knowledge-base/query.py --check
python -B knowledge-base/query.py --kind functions --topic charge-blade
python -B knowledge-base/query.py --id mh4.fn.combat.damage_accumulate --json
python -B knowledge-base/query.py --evidence EV-SOL-P1-FINAL-001
python -B knowledge-base/query.py --kind evidence --text selector --grade A
python -B knowledge-base/query.py --kind fields --topic monster-ai --grade U
python -B -m unittest discover -s tests -p "test_knowledge*.py"
```

For an exact filter on one column, use PowerShell. The example below returns the four rows classified as hardware observations. The query tool's `--text` option looks for words in **all** columns, so a search for the same words can return extra rows.

```powershell
Import-Csv -LiteralPath .\knowledge-base\indexes\evidence.tsv -Encoding UTF8 -Delimiter "`t" |
  Where-Object { $_.evidence_class -eq 'hardware observation' } |
  Select-Object id, region, grade
```

The tool reads the index files beside the script. It never connects to a game, emulator or debugger. The `--check` command checks row counts, unique IDs, grades, topics, links between tables, evidence totals and topic pages. Unit tests also check how it handles invalid examples.

## Original sources

The original catalog from December 25, 2026 keeps the original research IDs, titles, evidence labels and limits. It summarizes the records from the projects below.

| Source project ID | Original research project |
| --- | --- |
| `src.knowledge_base` | MH4G / MH4U Modding & Reverse Engineering Knowledge Base |
| `src.life_honing.main` | MH4G/MH4U Weapon Honing Life |
| `src.cb_gp.early` | MH4G Charge Blade GP research |
| `src.cb_gp.release_docs` | Charge Blade public release documentation, derivative of the GP research |
| `src.damage_display.hud` | Native MH4G damage-display HUD research |
| `src.damage_display.aggro_peer_hp` | MH4G large-monster aggro and peer damage research |
| `src.framework.r3` | MH4G unified mod framework R3 |
| `src.external_archive` | Other archived sources cited by the original catalog whose project root was outside its source-project table |

Use `source_card` for the relative path to the original research note and `source_locator` for the name of its supporting file. A reference may point into the owner's private archive. Full reports, game data, raw databases, instruction listings, captures and personal paths remain there.

When you add findings, record the exact build, supporting observations and any counterexample. Keep older mistakes visible with their corrections. Check each region independently and read the current component guide before applying a historical result.
