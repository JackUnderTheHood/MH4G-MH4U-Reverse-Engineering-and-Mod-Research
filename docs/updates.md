# Updating a component

## Compare the files first

The original projects are the source of the historical results. The private `source-map.json` records two hashes for each imported pair, one for the original and one for the copy here. The [public import list](../catalog/imports.json) uses relative names.

Set `$PrivateMap` to the absolute path of your private `source-map.json` for the first command. You can run the other commands without it. They show where the Q20/Q21 code came from, which builds use it, and which components depend on QoL.

```powershell
python -B tools/sync.py --dry-run --baseline $PrivateMap
python -B tools/trace.py qol/src/q20_q21.inc
python -B tools/impact.py --path qol/src/q20_q21.inc
python -B tools/impact.py --component qol
python -B tools/impact.py --graph
```

The dry run compares the registered files. It also looks for new files in the checkout and in the top level of each watched source folder. It never edits, deletes or merges files. Keep the report private because it contains local paths.

| Exit code | Meaning |
| --- | --- |
| `0` | No changes found |
| `2` | Differences to review |
| `1` | The comparison could not finish |

- If only the original changed, review the new version for import.
- If only the local copy changed, keep the edit while you review it.
- If both copies changed to the same contents, the report says `converged`. If both were removed, it says `deleted-both`.
- If the changes differ, compare both versions before deciding. Deleting one copy while editing the other counts as a conflict.

The two hashes let the tool handle differences that already existed, such as line endings and regional patches. Files left out of the import stay in the historical record. To watch another folder, add its path, filename patterns, known immediate filenames, component and project to the private watch list.

After reviewing a change, save the previous record. Update the private baseline for the reviewed pairs only and run the comparison twice. Neither run should change any files. When the maintainer switches development to this repository, edit the owning component here and rebuild the packages that use it.

## Exercise 1 · Change a GP predicate

Run `python -B tools/demo.py`. In a temporary copy, it rebuilds all six IPS files, replaces the hold marker in the Japanese Combined source with a deliberately invalid test value, and rebuilds all ports. The verifier catches the changed code in every Combined patch. All three Fast Morph files and all branch records remain unchanged. Restoring the original file reproduces the six starting hashes.

The release graph requires a recheck of the two standalone Life revisions and the three v6 kit layouts. The 3GX builds use a separate version of this condition. Check `python -B tools/impact.py --component cb-gp-shared` and the relevant regional callback inventories before editing that implementation. Preserve the original publication in [regional releases](../weapons/charge-blade/research/regional-releases.md). For a gameplay change, give the source a new version and record which moves and inputs you tried. Check when the guard opens, whether it blocks a hit, and how recoil, the shield and phials respond. Restore the previous complete package to roll back.

## Exercise 2 · Change one terrain area

`tools/demo.py` also creates three small test maps, one per region, changes only `m01a08` and verifies the exact delta and rollback sets. It maps the change to Azahar and Luma for every title. Each of the six routes preserves the other 44 paths. Both synthetic quest conversions remain unchanged. Reverting the one changed member recovers all 45 paths on each route.

For a real update, start with the last verified [set of map files](../terrain/flattened-terrain/recipes/release-chain.json). Keep the previous plan, archive and SHA-256 in the private workspace. Record the new edit and its coordinates. Check fixed edges, collisions, area transitions, object placement and lighting.

Use the [transfer checker](../terrain/shared/README.md) to compare the original and complete sets, the changed files, the rollback files and each destination path. Run `python -B tools/impact.py --component flattened-terrain` to find the affected builds. If only a map changed, check whether the program stayed the same. Update the affected packages and their release records. To undo the edit, restore the matching earlier resources.

## Recording a new revision

Keep the old version. Give each changed file a new entry in [stages](../catalog/stages.json). Store the full file or a unified diff against a file with the same owner and build recipe. Check the hash of the diff and the hash of the file it produces. Update only the builds that use the new file. Store the new output hashes separately. Investigate a mismatch before accepting a new hash.

Update the feature note, component README, [evidence](../catalog/evidence.json), [release](../catalog/releases.json), [module](../catalog/modules.json) and affected [kit](../catalog/kits.json) records, plus the [changelog](../CHANGELOG.md). Review changed paths individually before updating their entries in `catalog/allowlist.json`. Each entry is a forward-slash path and the exact SHA-256 of its bytes. The list excludes itself. Never approve a directory with a wildcard.

Complete [the release review](release-process.md) before publication.
