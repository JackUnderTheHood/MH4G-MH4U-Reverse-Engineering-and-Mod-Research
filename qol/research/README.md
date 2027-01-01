# Check QoL without running the game

Run these tests from the repository root using Python's standard library. They check calculations, record formats, expected files and examples of game behavior. They leave the game, emulator, saves and installation alone. A test here cannot confirm how an effect looks on screen.

```sh
python -B -m unittest discover -s tests -p "test_qol*.py"
python -B -m unittest discover -s tests -p "test_life*.py"
```

## What the reference files cover

| File | Scope |
| --- | --- |
| `gathering_repeat_model.py` | Checks when the game can offer one repeat after a completed action. A change in button state or player calls for a fresh check. |
| `gathering_cycle_tracker.py` | Pairs the start and end of a Q9 action. The game must still check the target and whether a repeat is allowed. |
| `whetstone_policy_model.py` | Q1/Q2 bounded sharpening arithmetic and guards, restoring the current weapon limit. |
| `whetstone_loader_lifecycle.py` | Models the old CRO loader, including how it keeps resources after a failure. The 3GX loader works differently. |
| `q10-initial-contract.json` | Original static-only item-combination contract, preserved with its historical status. |
| `q19-feedback-test3-changes.json` | Authored exact-hash Q19 patch data and accepted original/earlier-feedback parent selection. |
| `q19-feedback-test3-evidence.json` | Bounded historical offline replay summary and source/link identities. |
| `regional-fix-owner-roles.json` | Exact actor-versus-HUD source role review, including eight Western source changes. |
| `release-ledger.json` | Compact identity map extracted from independent versioned release manifests. |
| `q17-feedback-atlas-rebuild.json` | Exact raw atlas reconstruction hashes from the local JPN v1.1.12 and v1.1.13 private resource archives. |

The **Gathering QoL** switch controls speed, whether you need a tool and whether the game consumes it. The tests check those rules separately. Ordinary gathering and carving never need a tool. The game still controls cancellation and rewards. The early design used CRO modules. Today's 3GX builds use the [Shared Adapter](../../shared/adapters/README.md).

## Check the Q19 change on a copy

Set `$Q19Copy` to a copied `q19_small_monster_retreat.inc` for the region you choose.

```powershell
python -B qol/tools/q19_feedback.py --region jpn $Q19Copy
```

Replace `jpn` with `usa` or `eur` for the matching regional file. The verifier rejects unknown inputs. To keep the result, add `--output $NewFile` with a separate path outside the checkout. The tool verifies the expected hash before writing. The build still selects Q19 by profile.

## Recreate the Q17 feedback texture

Give [the atlas tool](../tools/q17_feedback_atlas.py) the original 512×512 ETC1A4 texture with `--atlas` and ten **different** LYT files, each with its own `--layout` argument. The tool checks how the layouts use the texture, looks for overlap and checks transparent gaps, pixels and the C++ lookup table.

Omit `--output` to verify the checksum only. With a new output path the tool writes the raw texture. Packaging the archive is a separate step. The Japanese 1.1.12 inputs reproduced the exact four-cell 1.1.13 texture.

## Run the two optional tests

The unit tests above skip one Q19 and one Life check unless you set these environment variables to private JSON file paths. Each file needs three keys, `jpn`, `usa` and `eur`.

| Environment variable | Value under each regional key |
| --- | --- |
| `MH4_Q19_PRIVATE_INPUTS_JSON` | Path to a copy of the original Q19 source file |
| `MH4_LIFE_PRIVATE_INPUTS_JSON` | Object with `native_image` and `gp_base` file paths |

Rerun the two test commands after setting the variables.

## Rebuild private Q14 and Q17 tables

Set `$work` and `$cfg` as in the [build guide](../../docs/rebuilding.md). You need all three clean update programs. Set `$JpnUpdateData` to the Japanese v1.2 `data` folder containing `quest01.arc` and `core_common.arc`. Set `$HistoricalHud` to `core_quest.arc` from Japanese QoL 1.1.12 or 1.1.13.

```powershell
python -B qol/tools/private_tables.py --config $cfg --data $JpnUpdateData --hud $HistoricalHud --out "$work\qol-tables"
```

[The generator](../tools/private_tables.py) reads the rotation gate, table literal and seven advanced groups in each target. It verifies 84 unique IDs and the JPN title/tier classification independently. A JPN label check alone would not prove the USA and EUR tables.

The same command measures the UI202 texture bounds and frame spans, excluding its own added panes. The two historic line-ending conventions yield four pinned inputs. Both HUD revisions produced the same four identities in this migration. The table generation consumes the previously authored HUD. Use the separate atlas tool for the feedback texture. No generated table belongs in the checkout.
