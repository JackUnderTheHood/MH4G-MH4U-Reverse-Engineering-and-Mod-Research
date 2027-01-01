# Phase 2 open research and missing evidence

This page is a dated baseline. Use the [Phase 3 review](phase3-gaps.md) for current decisions and the [named mapping history](../knowledge-base/regional/named-review.tsv) to see which individual entries changed.

This is the outstanding work from the [December 28, 2026 migration](research-migration.md). The questions below describe evidence that would change a conclusion. No new play session, debugger trace, emulator run or console test was part of this review.

## Follow-up on December 29

The [function comparison](../knowledge-base/regional/cross-reference/README.md) adds 19,148 strong inferences and 5,798 candidates for independent regional review. Another 1,214 Japanese records have no proposed pair. The original set of 37 candidates with Japanese roles can be recovered by filtering the [history](../knowledge-base/regional/named-review.tsv) to `previously_named = 1` and `previous_grade = C`. Read `grade` for the result of the latest review. A new study must identify the exact start in each build before a mapping can enter the reviewed list. The study grades below still describe the original questions.

## Start with the evidence that is missing

| Area | What we know | What would resolve the gap |
| --- | --- | --- |
| [Function identity](../knowledge-base/functions/README.md) | 25,482 entries still have unknown purpose. Another 359 have partial evidence, including [21 exact entries](../knowledge-base/functions/name-review.tsv) without a sufficiently supported name. Ten old cards lack an independent location. | Check a caller, a consumer and a counterexample at the same build. Keep a disputed entry separate from a containing range. The final reversed interval needs a separately established boundary. |
| [Call targets](../knowledge-base/functions/transfer-check.json) | 203 call candidates and 92 conditional branches remain unresolved. Eight matched calls lack a complete pair of owners. | Resolve the instruction mode and verify the exact target independently. An AI label or nearby entry cannot settle a mismatch. |
| [Western builds](../knowledge-base/regional/README.md) | 86 supported entry triples. Five of 70 layout comparisons lack both western values. | A complete US or European inventory needs its own verified inputs and boundaries. Each additional port needs regional evidence. |
| [GP and Valor](../knowledge-base/research/guard/README.md) | Native guard windows, recovery poses and custom actions have different owners. | Match direction, guard contact, visible effect and action acceptance in one case. Keep stowed aerial and shared-player cases separate from supported variants. |
| [Ring presentation](../knowledge-base/research/ring/presentation.md) | The reported dimmer image depends on the display setting in that comparison. | Compare emission, attachment, composition and final frames independently. A change in one image cannot identify a shader, antialiasing or audio cause. |
| [Health and damage](../knowledge-base/research/damage/damage-arithmetic.md) | The HP writer is later than the damage contribution. The Life arithmetic models differ at nonpositive inputs. | Establish whether the earlier gates let such an input through. Keep source identity and the final HP writer in the same event chain and distinguish local, peer and status damage. |
| [Native damage display](../knowledge-base/research/recovery/README.md) | A CPU record or arrival at a renderer entry can coexist with missing output. | Establish resource ownership across the asynchronous boundary, a matching consumer and visible output for the exact build. The current archive does not support a full native CRO rebuild. |
| [Plugin display](../knowledge-base/research/performance/README.md) | The P7 package is reproducible with three retained inputs. Some later timing and missed-attack cases lack the deciding sample. | Preserve the existing atlas, mesh and glyph measurements. A fresh independent regeneration would need the missing conversion steps. A delayed or missing number needs evidence from the same attack. |
| [QoL](../knowledge-base/research/qol/README.md) | Known rare departure routes, control combinations and expanded lists have bounded tests. | Separate Q19 rare paths and target limits. For Q22 the 100/30 limit, a full restart, multiplayer and console coverage remain open. Check the exact linked build before carrying a result forward. |
| [Layered equipment](../knowledge-base/research/appearance/README.md) | Some otherwise identical item exchanges look the same to the retained identifier. | Check an independent persistent identity and the preview after a move. Online appearance and different devices need separate evidence. |
| [Maps](../knowledge-base/research/maps/README.md) | All retained regular room-transfer tests and editor fixtures are accounted for. Some first-transfer support files are missing. | Preserve the 36 strip-count warnings per scan. Compare traversal, collisions, lighting and camera behavior separately. The original executable was not compared byte for byte. |
| [AI and ecology](../knowledge-base/research/monsters/README.md) | Particular call arguments, script boundaries and actor fields are known. | Find the consuming branch before assigning a target score or timer unit. Death, capture, travel and replacement require separate lifetime evidence. |
| [Single screen and HD](../knowledge-base/research/display/README.md) | The saved work covers selected scenes, controls, layouts and resources. | Check the invalid glyph against a known source and measure the complete display path before making whole-game performance claims. |
| [Adapter](../knowledge-base/research/adapter/README.md) | Package profiles and recorded hardware observations apply to specific builds. | Separate Old and New 3DS memory limits, service lifetime and audio timing. Matching program hashes do not add a new device test. |
| [Publication](clearance.md) | The local candidate contains reviewed text and metadata. Some sources have only a digest or an aggregate. | Keep the private originals. Review any additional material on its own merits and resolve project licensing and distribution conditions before publication. |

## All 80 grade U study findings

The table includes every U finding in the [study catalog](../knowledge-base/research/README.md). Open its linked article, then look up the ID for the exact build and limitations. The 92 candidate findings and the original ungraded object cards remain separate. The [earlier questions](../knowledge-base/topics/open-research.md) and [revision register](../knowledge-base/research/corrections.tsv) give historical context.

```sh
python -B knowledge-base/query.py --id QF405 --details
python -B knowledge-base/query.py --series monsters --grade U --limit 100
python -B knowledge-base/query.py --type former --search digest
```

| Finding | Open point | Study |
| --- | --- | --- |
| `SF048` | Hardware memory qualification by model | [adapter](../knowledge-base/research/adapter/loader.md) |
| `SF059` | Player audio distortion chronology | [adapter](../knowledge-base/research/adapter/audio-performance.md) |
| `AF069` | Flagged model component role | [appearance](../knowledge-base/research/appearance/equipment.md) |
| `AF100` | Indistinguishable item exchanges | [appearance](../knowledge-base/research/appearance/identity.md) |
| `AF257` | Historical Japanese resource parity | [appearance](../knowledge-base/research/appearance/text.md) |
| `AF308` | Raw desktop key bridge | [appearance](../knowledge-base/research/appearance/text.md) |
| `AF312` | Cross-device runtime validation | [appearance](../knowledge-base/research/appearance/validation.md) |
| `DF055` | Final outer damage causal link | [damage](../knowledge-base/research/damage/damage-arithmetic.md) |
| `DF152` | Online hunter attribution | [damage](../knowledge-base/research/damage/source-recognition.md) |
| `DF220` | Native CRO final drawing | [damage](../knowledge-base/research/damage/native-cro.md) |
| `DF239` | CRO coherent live acquisition | [damage](../knowledge-base/research/damage/plugin-rendering.md) |
| `DF273` | Dominant stock onset cost | [damage](../knowledge-base/research/damage/p7-validation.md) |
| `HF086` | Scaled cache invalidation mechanism | [display](../knowledge-base/research/display/projection.md) |
| `HF159` | Whole-game HD cost | [display](../knowledge-base/research/display/textures.md) |
| `HF168` | Invalid Japanese source glyph | [display](../knowledge-base/research/display/type.md) |
| `HF181` | End-to-end one-display playthrough | [display](../knowledge-base/research/display/status.md) |
| `GF050` | Direction and angle coverage | [guard](../knowledge-base/research/guard/guard-contact.md) |
| `GF141` | Candidate AED ownership storage | [guard](../knowledge-base/research/guard/regional-and-abi.md) |
| `GF142` | Combined AED and GP integration | [guard](../knowledge-base/research/guard/regional-and-abi.md) |
| `GF188` | Natural AED GP contact | [guard](../knowledge-base/research/guard/aed-recovery.md) |
| `LF107` | Extended phial families | [life](../knowledge-base/research/life/phials.md) |
| `LF132` | Untested direct-hit weapon classes | [life](../knowledge-base/research/life/weapons.md) |
| `LF133` | Auxiliary and status damage | [life](../knowledge-base/research/life/weapons.md) |
| `LF140` | Nested call strict stack alignment | [life](../knowledge-base/research/life/presentation.md) |
| `LF160` | First eligible visual variation | [life](../knowledge-base/research/life/presentation.md) |
| `LF161` | Shared standalone timer concurrency | [life](../knowledge-base/research/life/presentation.md) |
| `LF179` | Integrated zero-amount formula edge | [life](../knowledge-base/research/life/versions.md) |
| `MF037` | SBC part final word | [maps](../knowledge-base/research/maps/formats.md) |
| `MF067` | Actor layer ownership | [maps](../knowledge-base/research/maps/formats.md) |
| `XF004` | Over-grouped indexed region | [methods](../knowledge-base/research/methods/inventory.md) |
| `XF034` | Intended BC0 entry form | [methods](../knowledge-base/research/methods/short-leaf.md) |
| `XF045` | Same producer and reader root | [methods](../knowledge-base/research/methods/entry-provenance.md) |
| `XF055` | Unconditional nested-call stack alignment | [methods](../knowledge-base/research/methods/contracts.md) |
| `IF012` | Constructor secondary byte | [monsters](../knowledge-base/research/monsters/objects-lifecycle.md) |
| `IF029` | Quest spawn and online authority | [monsters](../knowledge-base/research/monsters/objects-lifecycle.md) |
| `IF040` | Candidate timer control | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF041` | Candidate timer value | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF047` | Target auxiliary column A | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF048` | Target auxiliary column B | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF049` | Target auxiliary column C | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF051` | Target normalized halfword | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF068` | Indirect selector re-entry | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF069` | Selector semantic use | [monsters](../knowledge-base/research/monsters/target-selection.md) |
| `IF120` | Reaction flags | [monsters](../knowledge-base/research/monsters/combat-hp.md) |
| `IF123` | Universal DamageResolved | [monsters](../knowledge-base/research/monsters/combat-hp.md) |
| `IF145` | Third ecology parameter | [monsters](../knowledge-base/research/monsters/ecology-departure.md) |
| `PF007` | Loader rollback and frozen boundary | [performance](../knowledge-base/research/performance/gx-cost.md) |
| `PF020` | Cold preparation freeze and observer control | [performance](../knowledge-base/research/performance/gx-cost.md) |
| `PF027` | Drain lead versus display completion | [performance](../knowledge-base/research/performance/retirement.md) |
| `PF030` | r9 stopped owner | [performance](../knowledge-base/research/performance/retirement.md) |
| `PF113` | Later 288 KiB limit and missing third attack | [performance](../knowledge-base/research/performance/host.md) |
| `QF037` | Physical QoL regression after package ports | [qol](../knowledge-base/research/qol/01-foundation-map-climate.md) |
| `QF093` | Intermittent R+A and Everwood validation | [qol](../knowledge-base/research/qol/02-gathering.md) |
| `QF111` | Mode-to-menu mapping | [qol](../knowledge-base/research/qol/03-item-flow.md) |
| `QF130` | Adjacent Wystone work field | [qol](../knowledge-base/research/qol/03-item-flow.md) |
| `QF275` | Q20 simultaneous target limit | [qol](../knowledge-base/research/qol/05-quest-ui-target-rewards.md) |
| `QF350` | Q19 remaining rare routes and runtime acceptance | [qol](../knowledge-base/research/qol/06-actions-monster-departure.md) |
| `QF377` | Guild Quest shared header field | [qol](../knowledge-base/research/qol/07-guild-quests.md) |
| `QF405` | Q22 actual full-capacity and hardware usage | [qol](../knowledge-base/research/qol/07-guild-quests.md) |
| `CF070` | Returning startup caller | [recovery](../knowledge-base/research/recovery/ownership-and-startup.md) |
| `CF077` | Startup-code circular dependency | [recovery](../knowledge-base/research/recovery/ownership-and-startup.md) |
| `CF135` | External owner and presented animation | [recovery](../knowledge-base/research/recovery/native-scheduling-frontier.md) |
| `CF142` | Protection across an asynchronous lifetime change | [recovery](../knowledge-base/research/recovery/owner-lifetime.md) |
| `TF138` | Output-root first reader | [renderer](../knowledge-base/research/renderer/consumer-packets.md) |
| `TF162` | Same-draw attachment mapping | [renderer](../knowledge-base/research/renderer/glyph-shader.md) |
| `TF164` | Execution permission fault | [renderer](../knowledge-base/research/renderer/visible-numbers.md) |
| `RF074` | EAN all-age sampler effect | [ring](../knowledge-base/research/ring/resources.md) |
| `RF198` | Anti-aliasing specific GP effect | [ring](../knowledge-base/research/ring/presentation.md) |
| `RF220` | Stereo condition GP brightness | [ring](../knowledge-base/research/ring/presentation.md) |
| `RF223` | Mixed audio delay attribution | [ring](../knowledge-base/research/ring/video.md) |
| `RF225` | Slope from video pixel shape | [ring](../knowledge-base/research/ring/video.md) |
| `RF242` | V046 live frame pacing | [ring](../knowledge-base/research/ring/integration.md) |
| `VF024` | Source-only special aerial object | [valor](../knowledge-base/research/valor/dispatch.md) |
| `VF025` | Stowed special aerial entry | [valor](../knowledge-base/research/valor/dispatch.md) |
| `VF046` | Shared-player physical selector | [valor](../knowledge-base/research/valor/discharge.md) |
| `VF047` | Shared-player physical selector | [valor](../knowledge-base/research/valor/discharge.md) |
| `VF048` | Shared-player physical selector | [valor](../knowledge-base/research/valor/discharge.md) |
| `VF064` | Source decay freeze | [valor](../knowledge-base/research/valor/discharge.md) |
| `VF096` | Early sheathe exit carrier | [valor](../knowledge-base/research/valor/defense.md) |
| `VF097` | Exhaustion request timing | [valor](../knowledge-base/research/valor/defense.md) |
