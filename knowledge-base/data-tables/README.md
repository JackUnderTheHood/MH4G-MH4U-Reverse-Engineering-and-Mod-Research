# Original data tables and game formats

Use the [register](registry.tsv) to trace a historical table. It records the stable table ID, source name, exact SHA-256, original and retained row counts, and the reason for each choice. These are 118 research tables. A table can describe a game asset, a test or a set of functions. This count does not estimate the number of native data tables in the game.

## Find a record

| Question | Read first |
| --- | --- |
| Which hit, motion or phial produced this number? | [Charge Blade moves](combat/charge-blade-moves.tsv), [events](combat/charge-blade-damage-events.tsv), [motion-value candidates](combat/mv-source-candidates.tsv) and [hit records](../research/resources/native-tables.md) |
| Where do the damage-number studies disagree? | [Semantics](damage/semantics.tsv), [clocks](damage/time-source-review-536.tsv), [interfaces](damage/gui-mh4g-interfaces.tsv) and [later findings](../research/damage/README.md) |
| What owns a renderer packet? | [Engine objects](render/engine-object-map.tsv), [field relations](render/engine-field-relations.tsv) and [producer lifetimes](../research/renderer/producer-consumer.md) |
| Does a monster actor have a valid target? | [Field contracts](ai/field-contracts.tsv), [target writers](ai/target-writers.tsv), [lifecycle](ai/lifecycle-transitions.tsv) and [selector research](../research/monsters/target-selection.md) |
| Why do two candidate IDs name the same address? | [Canonical IDs](identity/phase5a-canonical-identity-mapping.tsv), [conflicts](identity/phase5a-identity-conflicts.tsv) and [queue audit](../research/methods/identity-recheck.md) |
| What does a resource contain? | [Archive and layout formats](../research/resources/README.md), [map and collision records](../research/maps/formats.md), [EFL and EAN](../research/ring/resources.md) and [appearance banks](../research/appearance/outfits.md) |

```sh
python -B knowledge-base/query.py --type dataset --search vtable
python -B knowledge-base/query.py --type fact --search "action group" --details
python -B knowledge-base/query.py --type table --series qol
python -B knowledge-base/query.py --type format --series maps
python -B knowledge-base/query.py --xref 402568
```

## What was retained

- **88 tables with reviewed columns** give 3,214 rows. The sections are [combat](combat/), [damage display](damage/), [AI](ai/), [rendering](render/) and [identity](identity/). Source line numbers and evidence IDs let a maintainer compare an entry with its private original.
- **Two summaries** retain counts for 1,221 commands across [28 script entries](ai/script-commands.tsv) and 5,432 words across [56 vtable samples](ai/vtable-slots.tsv). Execution and whole-class ABI remain open. No script byte sequence or table of raw virtual addresses is needed for these totals.
- **One edge review** preserves 15,863 AI reference assessments in [part one](ai/relations-review-20261023-1.tsv), [part two](ai/relations-review-20261023-2.tsv) and [part three](ai/relations-review-20261023-3.tsv). The `match` column is a historical classification. To check the encoded target, join `ai_review` to `xref` on `xref` in the [local database](../tools/README.md). Of 15,328 original call labels, 15,326 agree with the later target check. Another 530 rows are conditional branches and five have unknown type. The separate 148 [decision helper calls](ai/decision-helpers.tsv) have their own supporting observations.
- **27 tables without a row export** cover 16,792 original records. All 27 now have an individual [review](review.tsv) tied to their source digest. The historical label `source only` describes the raw-row policy. [Damage priorities](../research/reviews/numbers.md), [drawing evidence](../research/reviews/drawing.md) and [AI corrections](../research/reviews/relations.md) explain what can be used. The other 91 tables retain their original projections.

In the review, `short_rows` counts data rows starting at one after the header. Five records across two plans are one cell short. The table of shader blocks has one extra blank line. A full-width row can still have an empty value or unknown grade. Counts and file hashes describe the historical inputs. They do not grant permission to copy raw captures.

[Column repairs](repairs.tsv) document 38 rows where a missing cell could shift a value under the wrong heading. The private originals retain their exact bytes. Empty cells or unknown grades must survive a future import. The [calculated counts](../validation/coverage.json) separate the 3,214 rows and 84 summaries from the 15,863 edge reviews. Some rows have several independent grades or no single grade. Do not combine them with study findings as though each were a new experiment.
