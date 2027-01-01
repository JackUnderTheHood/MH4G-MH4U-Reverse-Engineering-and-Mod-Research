# Type registrations that change by region

The sweep recovered 951 labels in Japan and 993 each in the US and Europe. All 950 common labels agree on key, parent label, high flags and observed allocation route. Their requested size can still change.

| Registered identifier | JPN bytes | USA and EUR bytes | Western change |
| --- | ---: | ---: | ---: |
| aDemo | 602692 | 602368 | −324 |
| nSwkbd::GUI::GridKeySet | 2600 | 2472 | −128 |
| sGameControl | 16656 | 16848 | +192 |
| sLoadSub | 1236 | 1240 | +4 |
| sMhLayout | 592 | 584 | −8 |
| sMhMain | 848 | 856 | +8 |
| sNetControl | 65736 | 67144 | +1408 |
| sQuest | 60088 | 62144 | +2056 |
| sUserData | 852952 | 852956 | +4 |

These numbers are registration and allocation amounts. They do not describe file sizes or establish individual member offsets. For example, the increase of `0x808` for `sQuest` agrees with the shift of the [notice suppression byte](../frame_dispatch/entry.md) in `HGF012`. Compare the [quest manager](../quests/state.md) and the specific load or store before moving a hook. The size delta alone cannot place a member.

Only the Japanese sweep registered `sSaveConvert`. All 43 additional Western identifiers appear in both Western programs. They include GUI types, font filters, subtitles and a language selection scene. A regional absence in this sweep does not establish that the other version lacks the feature. Keep the Japanese-only initializer and factory unpaired.

## How to reproduce

Run these commands from the checkout. The first checks public metadata. The second needs the three private stock images, the local configuration and the ARM replay dependencies described in the [environment guide](../../../docs/development-environment.md).

`python -B knowledge-base/tools/class_directory.py`

`python -B knowledge-base/tools/class_directory.py --config PRIVATE/local.json`

Try the directory through the research query. Use `--region usa` or `--region eur` for a single version. Without a region the table includes all matching builds.

```text
python -B knowledge-base/query.py --native-type sQuest
python -B knowledge-base/query.py --native-type "different sizes" --limit 27 --json
python -B knowledge-base/query.py --native-type "Western only" --region eur --limit 43
```

The [archive dispatch study](../file-types/dispatch.md) has 89 resource rows in Japan and 93 per Western program. All 275 agree with the broader sweep. Their stream and cleanup tests are additional evidence specific to those resource families.
