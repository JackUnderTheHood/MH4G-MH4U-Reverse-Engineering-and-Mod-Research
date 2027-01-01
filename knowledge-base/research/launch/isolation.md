# Which other callbacks does a failed check affect?

Use the same title and linked hash as the [admission study](admission.md). Every trial starts from a new CPU instance. A site-specific framework refusal rejects every attempt at that site. A word trial flips the low bit in the local program copy before admission. The latter may fail a test that runs before a whole group is attempted.

## Results in 1.2.8

The six runs cover 12,378 individual challenges. The complete ordered observations for the two platforms agree within each region, so the portable ledger stores each regional case once. Counts below are **missing callback sites at the end of the trial**. The JPN value comes first when the results differ. Counts do not indicate how often a fault occurs during play.

| Challenged callback | SDK refusal | Word change | What to inspect |
| --- | ---: | ---: | --- |
| `GqValidateHook` | 31 | 31 | The first path removes 13 successes. The other rejects the group before those installs. Each of the 31 sites was challenged both ways |
| `SharedPlayerClockReplay` | 69 | 69 | Several callers depend on a single shared owner |
| `GpResultReplay` | 53 | 111 | Four requests for the refused site. The earlier word check has broader reach |
| `StartModInputHook` | 1 | 4 | The menu callback is unready in both cases |
| `OutfitClearHook` or `FittingHook` | 1 | 1 | Check the specific operation even when most hooks remain |
| `EditPollHook5` | 3 / 2 | 3 / 2 | Poll, controller and the JPN strip form a dependency chain |
| `KeyPadHook6` | 2 / 1 | 2 / 1 | The JPN strip depends on the controller |
| `HanPanelHook6` | 1 in JPN | 1 in JPN | No Western registration |
| `unified_upper_entry` | 8 | 8 | Different from a software fallback after seven early registrations |

A separate word in the Charged Slash check is at `0x00CA92A8` in Japan, `0x00CC4350` in the US and `0x00CC43A0` in Europe. Changing it leaves **every hook present** while bit one is refused. Always inspect menu state as well as the callback count. Conversely, 211 Japanese and 210 Western word trials per profile preserved both the complete set and the monitored startup state. Other states or later consumers may still change.

## Read the files or run the checks

1. Find the primary callback in [release-hooks.tsv](../../regional/release-hooks.tsv). Its ID works for all supported regions. Empty cells mean this release does not request that callback there. The history column links to the [earlier observations](../../regional/hook-map.tsv). Four release sites have separate appearance evidence in AF200, AF272, AF288 and AF289. A hook address is not necessarily a function start.
2. Search [startup-cases.tsv](../../regional/startup-cases.tsv) by region, test type and absolute address. An empty hook field marks a non-site word. `read32` means through a modeled framework read, `direct` is a CPU read and `both` means both methods saw the same aligned word. Fingerprint trials are in the separate identity controls.
3. Resolve the effect ID in [startup-effects.tsv](../../regional/startup-effects.tsv). `cold` counts surviving registrations just after the patch step. `tries` counts all attempts. `successful` includes callbacks that were later removed. `attempts_at_site` counts attempts at the refused site, including the first. `removed` preserves removal order and `absent` describes the final missing set. Both use zero-based **default** slot numbers in that region. A range includes both ends. Do not use a slot number from a different profile.
4. The masks show availability, enabled choices and refusals. `blocked` and `first` are startup diagnostics. Read `route`, `start`, `box`, `guild`, `terrain`, `valor` and the damage, software and code columns separately. `choice` is a supplementary style query. The order digest covers attempted addresses and phases in order. [The reader](../../tools/startup_tables.py) expands all sets, checks their arithmetic and recreates each full result digest. The digest includes the style vector.

Run from the repository root with the [local environment](../../../docs/development-environment.md). Only the first command needs no private files. A complete sweep is much slower than the admission and example checks.

~~~powershell
& $Python312 -B knowledge-base/tools/startup_check.py
& $Python312 -B knowledge-base/tools/startup_check.py --config $cfg --linked $Links
& $Python312 -B knowledge-base/tools/startup_check.py --config $cfg --linked $Links --region jpn --site 0x00B05488
& $Python312 -B knowledge-base/tools/startup_check.py --config $cfg --linked $Links --matrix
~~~

Here `$Links` contains the four ELF files from the rebuild. Optional `--platform Azahar` or `--platform Luma3DS` restricts execution. The sample covers 118 challenges across six profiles in addition to the identity, normal and memory controls. The full sweep uses the union of observed word reads **inside the supplied initialized image** on the successful launch path. It does not sweep all game memory, combinations of failures, every changed bit, live threads or later gameplay. Callback registration alone cannot verify native behavior.
