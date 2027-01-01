# Research index

Pick the question closest to what you saw in the game. Each component keeps its own detailed findings, while the [evidence register](../catalog/evidence.json) records scope, method, limits and supporting material.

| Question | Read first | Follow the evidence |
| --- | --- | --- |
| Did the Guard Point open? Did it block a hit or trigger a burst? | [Charge Blade hub](../weapons/charge-blade/README.md) | [Transition and result paths](../weapons/charge-blade/research/native-mechanics.md) · [later charge entries](../weapons/charge-blade/research/charge-combos-and-presentation.md) |
| Does a Valor or Hybrid command suppress another input? | [Valor mechanics](../weapons/charge-blade/valor/research/combat.md) | [Command tables](../weapons/charge-blade/valor/tools/README.md) · [Q18](../qol/src/q18_directional_control.inc) |
| Did HP change or did an effect play? | [Life eligibility](../equipment/honing-life/research/validation.md) | [Damage event families](../knowledge-base/topics/damage-resolution.md) · [Life evidence](../knowledge-base/topics/honing-life.md) |
| Whose health is the HUD showing? | [Regional corrections](../qol/features/regional-fixes.md) | [QoL source ownership](../qol/ownership.md) · [native infrastructure](../knowledge-base/topics/native-infrastructure.md) |
| Why did a visible setting change? | [Feature definitions](../qol/features/README.md) | [Stored switch bits](../qol/settings/README.md) · [feedback experiments](../qol/features/feedback.md) |
| Can an equipped item keep its appearance after an upgrade? | [MTG1](../equipment/layered-equipment/research/persistence.md) | [Interface and model selection](../equipment/layered-equipment/research/native-interfaces.md) |
| What changed in one area? | [Map changes by version](../terrain/flattened-terrain/README.md) | [Author plans](../terrain/flattened-terrain/plans/) · [routing](../terrain/shared/README.md) |
| Was a damage event actually displayed? | [Shared methods](../combat/damage-display/shared/README.md) | [CRO evidence limit](../combat/damage-display/native-cro/README.md) · [3GX observations](../combat/damage-display/plugin-3gx/README.md) · [rendering](../knowledge-base/topics/rendering.md) |
| What did earlier investigations leave unresolved? | [Knowledge base](../knowledge-base/README.md) | [Monster AI](../knowledge-base/topics/monster-ai.md) · [unknowns and disproved claims](../knowledge-base/topics/open-research.md) |

## From a symptom to an implementation

Start with one of the [40 development cases](../knowledge-base/development/README.md). For example, compare the [stock quantity selector](../knowledge-base/research/field_checks/selection.md) with the [whetstone callback](../qol/src/q12_whetstone.inc). If an effect changes intensity, check [the sort paths](../knowledge-base/research/field_checks/sort.md) before attributing it to a bias.

The [Phase 3 comparison](phase3-migration.md) separates entry evidence from internal blocks. Use [the field index](../knowledge-base/objects/README.md) for owners and [the format directory](../knowledge-base/formats/README.md) for on-disk data. Read the [validation limits](phase3-gaps.md) before porting a change.

```sh
python -B knowledge-base/query.py --native-type sQuest
python -B knowledge-base/query.py --id WCF120 --details
python -B knowledge-base/query.py --id J12-18318 --details
```

## Search across components

Start with the [subject list](../knowledge-base/research/systems.md) or the [study catalog](../knowledge-base/research/README.md). Use the [function guide](../knowledge-base/functions/README.md) to distinguish an entry from a hook inside it. For a start in another region, use the [function cross-reference](../knowledge-base/regional/cross-reference/README.md) or [search by Japanese role](../knowledge-base/regional/cross-reference/named.md). The [mapping guide](../knowledge-base/regional/README.md) covers hooks, internal blocks and fields. The [coverage report](research-migration.md) states which counts refer to original files, distinct functions or reviewed findings.

```sh
python -B knowledge-base/query.py --stage Q13 --details
python -B knowledge-base/query.py --system 10 --grade U
python -B knowledge-base/query.py --object GuildQuestJournal --offset 0x08 --details
python -B knowledge-base/query.py --mechanic "Charge Blade Guard Point" --type study --limit 100
```

The stage query returns a historical alias. The offset query follows one field whose size is known but whose meaning is open. See the [developer guide](../knowledge-base/tools/README.md) for other filters.

## Follow a result back to its source

Run these two examples in the repository root. The first looks up the Q20/Q21 source file. The second lists Monster AI fields whose meaning is still unknown.

```sh
python -B tools/trace.py qol/src/q20_q21.inc
python -B knowledge-base/query.py --kind fields --topic monster-ai --grade U
```

The trace shows which project supplied the file. Look up the `evidence` value in the [evidence register](../catalog/evidence.json). For this example, `qol-feedback` links the Valor changes to the QoL notes.

The [import map](../catalog/imports.json) records the original files. The [reviewed file list](../catalog/allowlist.json) records the copies in this repository. Their checksums can differ if we changed the layout or documentation. The full paths and working records stay private.

## Read a research grade

The [311 historical evidence records](../knowledge-base/indexes/evidence.tsv) keep their original grades. **A** means confirmed under the stated conditions, **B** a strong inference, **C** a possible explanation, **U** unknown and **X** disproved. Finding an equivalent function in another region tells you where to look. You still need a separate test to establish what happens during play. See [rebuild results](verification.md) for the checks performed on this repository.
