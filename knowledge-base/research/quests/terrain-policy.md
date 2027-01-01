# Flattened Terrain v1.2.8 reads the wrong manager field in MH4U

**Impact.** On USA and EUR the tested stage callback can enable a terrain route while the required placement member is absent, refuse a valid edit, or leave an already edited member unchanged during a conflicting restore. The common case with a valid matching member and an unlisted neighboring value works in all six profiles. The frequency of the other states during normal gameplay is unknown.

## How to reproduce the distinction

1. Read [the native manager layout](state.md). The setter, counter writer, intro and result projection distinguish the word at +0xAD50 in MH4U from the signed counter at +0xAD4C. Japan has the same fields at +0xAD4C and +0xAD48 respectively.
2. Read [the released policy source](../../../terrain/flattened-terrain/src/terrain.inc) and the actual [linked-image replay](../../tools/terrain_policy.py). In every profile the first manager read after following the global pointer is at +0xAD4C. It masks the result to 16 bits. The resource pointer itself uses the correct regional displacement.
3. Hold installation, requested option, stage and room prerequisites fixed. Start with both verified VFT1 tables loaded. Vary the genuine current code, its neighbor and the resource separately. Compare activation **and** the complete synthetic member against an independent decision supplied with the native code.

The callback checks if the first ID needs an edit. When it does, a missing member or a different member ID blocks activation. When it does not, a valid member on the same stage can supply a second ID and select its own table row. A missing member then permits the stage. That fallback explains why valid-resource tests alone can miss the difference.

| Current / neighbor / member | JPN outcome | USA and EUR outcome |
| --- | --- | --- |
| 102 / 99 / 102 | Active and edited | Active and edited |
| 102 / 99 / absent | Declined | Active without a member |
| 99 / 102 / absent | Active | Declined |
| 102 / 201 / 102 | Active and edited | Declined |
| 201 / 99 / 102 | Declined | Active with the other member edited |
| 102 / 99 / malformed header or wrong stage | Declined | Active without an edit |
| 102 / 99 / mixed edit baselines | Declined | Declined |
| 102 / 201 / 102, disabling an edited member | Restored | Remains edited |

These are controlled inputs. For example, 102 and 201 are both present in the private tables. They are used to force disagreement, with no claim that a particular order of play produces it.

## Run the linked callback

```text
python -B knowledge-base/tools/terrain_policy.py --elfs UNIVERSAL JPN USA EUR --packages ZIP1 ZIP2 ZIP3 ZIP4 ZIP5 ZIP6
```

Use the four pinned ARM ELF files and the six [standalone packages](../../regional/packages-128.tsv). The order within each option is immaterial. The tool accepts exact digests only. It maps the linked segments in an isolated ARM11 CPU, sets up an invented manager and v005 backing, and executes the stage callback. It intercepts process reads, writable-memory probes and room prerequisite fetches. It does not run the plugin loader, install a hook or use an emulator service. Member data consists of the few required fields, chosen edit words and a guard. No player data is required.

Each target and region runs 305 enable cases, 305 repeats, 305 restores, 305 missing cases, 305 conflicts and 12 additional controls. All 915 ordinary transactions per profile match. Out of 9,222 launches, 616 per Western profile and none in JPN differ from the predicate using the native code. The [outcomes](../../regional/terrain-policy.tsv) count differences once per launch, even when both activation and editing differ. These tests deliberately oversample conflicts. They do not estimate the proportion of affected players.

## Advice for a new implementation

Keep the existing release intact for reproduction. Put the code displacement in the same versioned profile as the resource slot. Check the global, the code and the member lifetime separately. If the operation requires an edit, reject missing or conflicting evidence before activating the stage. Review fallback semantics separately when the current ID is outside the table. Use the [reversible edit contract](../extensions/terrain-edits.md) and check a second departure with cached data. A new build must rerun the matrix with its own identity and expected decisions. A patched release, normal prevalence, actual terrain and final positions have not been verified here.

The [findings](findings.tsv) keep the earlier interpretation under QNF073 and the linked results under QNF074–077.
