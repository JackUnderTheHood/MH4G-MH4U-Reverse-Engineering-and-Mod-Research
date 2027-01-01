# Comparing Japanese, US and European builds

Choose the game and update first. The [target register](../../catalog/targets.json) identifies MH4G JPN v1.2, MH4U USA v1.1 and MH4U EUR v1.1 by program hash and title ID. Only the Japanese update has a complete, checked structural inventory in this collection.

For starts outside that inventory see the [independent structural surveys](reach/README.md). They cover three programs, including Thumb paths and repeated bodies. Compare the [named review](named-review.tsv), [CPU tests](../research/regions/cpu.md), [port paths](../research/regions/ports.md) and [unresolved comparisons](../research/regions/disagreements.md).

## Find a function in another region

The [function cross-reference](cross-reference/README.md) covers all 26,246 Japanese records. It gives both Western addresses for 25,409, including 3,398 [reviewed mappings](cross-reference/confirmed.md). Read the grade before relying on a candidate. The [list by Japanese role](cross-reference/named.md) helps when you know what a function does. To find a hook inside the function or a field in an object, use the separate tables below.

## Follow one location

```sh
python -B knowledge-base/query.py --address 0x00919598 --links none --json
python -B knowledge-base/query.py --region usa --address 0x0092FD6C --details
python -B knowledge-base/query.py --id map.life.native_apply --details
python -B knowledge-base/query.py --region eur --type offset_map --object CharacterOwner
```

| Logical identity | JPN | USA | EUR | Meaning |
| --- | --- | --- | --- | --- |
| `J12-16091` | `0x00919598` | `0x0092FD6C` | `0x0092FDA4` | Damage accumulator entry. Several hits can precede an HP update. |
| `J12-21199` | `0x00BCFBEC` | `0x00BE9C14` | `0x00BE9C64` | Listed resolver entry. Several Life and damage records refer to this function. |
| `map.life.native_entry` | `0x00BD1AF0` | `0x00BEBB18` | `0x00BEBB68` | Internal eligibility block. The name comes from the earlier study. |
| `map.life.native_apply` | `0x00BD1C18` | `0x00BEBC40` | `0x00BEBC90` | Presentation call site. The JPN HP call is earlier at `0x00BD1C08`. See [Life presentation](../research/life/presentation.md). |
| `offset.AF002` | `+0x58` | `+0x5C` | `+0x5C` | Character save reference within the named owner. Resolve the owner first. |

The first two rows already have different US-to-European shifts. An exact match in one function says nothing about the next one. A blank address or `U` means the mapping is open. A reported US address does not fill an empty European cell.

## What each table supports

- [entries.tsv](entries.tsv) reduces 3,415 grade A supporting records to 3,398 distinct three-way entry identities. Each must land on a listed Japanese start with a function, entry or virtual-method role. A conflict at any one regional address stops regeneration. The authority column points to the evidence for each match. These reviewed starts still need separate evidence for internal offsets and boundaries.
- The [13 earlier mappings](../indexes/regional.tsv) and [method notes](methods.tsv) include data, interior sites, an overlay and two entry identities. [symbols.tsv](symbols.tsv) preserves 140 historical regional labels. A label alone cannot supply a preferred name or a new mapping.
- [offsets.tsv](offsets.tsv) gives 70 scoped layout comparisons. Of these, 65 have three offsets and five remain JPN-only. Six of the 65 change across regions. The `domain` column distinguishes a native location, a build profile and a plugin's own format. Eight rows describe plugin layouts. Read the named base and [field evidence](../objects/README.md) together.
- [hook-map.tsv](hook-map.tsv) groups 277 site identities by owner, phase, unit and build scope. Meadow has 230 shared rows, five Japan-only rows and five US/European pairs. This gives 235 sites per title. Feedback test.7 adds two more in Japan. The 59 [shared header sites](../../shared/regions/README.md) overlap with the larger lists. Q22 and outfit studies contribute 31 and four further rows respectively. A hook inside a function does not add a function to the inventory.

## Match the build before using a result

The [six official v1.2.8 archives](packages-128.tsv) contain 560 file entries. The offline comparison checked every member, archive digest and plugin digest against the two release manifests. The three Azahar archives share a plugin with a 10 MiB profile. The three Luma3DS archives each use a regional plugin with a 5 MiB profile. The manifests record no hardware test. These six inspections are separate from the [36 historical kit reconstructions](../../docs/verification.md).

The [study comparison](study-builds.tsv) asks a different question. It compares the test program's linked ELF digest with the ELF digest in the official manifest for the same region and platform. All six outfit records match. Only the JPN Luma3DS Q22 record matches. All 31 Guild Quest hook sites in each regional study agree between the platform records and pass the stock instruction check. Five changes in linked build identity still limit which test results can be carried forward.

The [gameplay actor and HUD owner](../../qol/features/regional-fixes.md) are separate roots. Preserve old [GP patch constants](../research/guard/regional-and-abi.md) within their release. Use the [adapter study](../research/adapter/identity.md) for later R2 builds. For the exact commands and required inputs, see [regional verification](../tools/README.md).
