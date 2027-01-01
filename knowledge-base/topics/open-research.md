# Open research and evidence limits

Topic ID `kb.topic.open-research`. [Functions](../indexes/functions.tsv) · [Evidence](../indexes/evidence.tsv)

## What did the scan count?

The September 4, 2026 Phase 3 scan identified 26,246 function entries in MH4G JPN v1.2. It left every meaning at U and assigned no preferred names. The structure and tags helped researchers choose where to look first. The initial review linked only 19 functions to existing research. One unusual address range remains on record.

The 159 later cards describe researched cases. The [full structural index](../functions/README.md) now links them to individual entries and explains why the final row has no usable range. Original instruction text and raw databases remain private.

The [current open questions](../../docs/research-gaps.md) include disputed call targets, build differences and evidence that could resolve each question. To see all revisions, follow a [correction](../research/corrections.tsv) from the earlier claim to its current record.

## Representative unknowns

| Priority | Open question | What would help answer it | What can go wrong |
| --- | --- | --- | --- |
| P0 | Which attack caused the final HP change? | Same-invocation helper phases, later writer ordering and source token | Several contributions aggregate into one HP update |
| P0 | What updates the HUD and its timer? | Natural dispatcher and same-generation publication/consumer, then completion evidence | CPU record exists without a visible or completed draw |
| P1 | Which move and motion value produced the hit? | Native action/motion/emitter correlation and bounded arithmetic trace | Contact count changes without uniquely identifying an action |
| P1 | How does the monster choose a target? | Exact base and caller path, relevant argument consumer, separate runtime behavior | The r3 byte controls a branch while the r10 stack value reaches a different argument |
| P1 | Did a monster die, get captured or leave? | Explicit witnesses for death, capture, replacement or cleanup | Zero HP while the object remains present |
| P1 | Does another region use the same layout? | Independent confirmation in each target image | Similar branch layout supports a false alias |

These follow the current public topics [Damage resolution](damage-resolution.md), [Rendering](rendering.md), [Charge Blade](charge-blade.md), and [Monster AI](monster-ai.md).

## How to look up a correction

Run this command in the repository root to find the rejected Fast Morph v3 implementation.

```sh
python -B knowledge-base/query.py --kind evidence --grade X
```

There is one X row in the original evidence table. The [research series](../research/README.md) add 134 X findings. See both the earlier claim and the reason for the revision with `python -B knowledge-base/query.py --id XF074 --details`. Other corrections appear inside A-grade records because those records confirm **why** an earlier claim failed. For example, the Japanese damage accumulator was once mistaken for the final HP writer. The [rendering notes](rendering.md) also distinguish a real scheduler call from a discredited clock update.

## How to check an open question

Choose one game version and one claim. Record its source card, evidence ID and the part of the program or recording you checked. Look for a result that would distinguish your explanation from its counterexample. Grade that claim A, B, C, U or X. Keep any remaining uncertainty at U and preserve the earlier evidence when you correct a name or address.

These questions come from the Phase 3 scan, the project status review and the earlier work orders. The raw inventory and generated files remain in the original archive.
