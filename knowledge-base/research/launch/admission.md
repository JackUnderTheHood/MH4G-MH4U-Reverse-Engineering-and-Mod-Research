# Can the linked plugin select this title?

Use this check after [rebuilding 1.2.8](../../../docs/reproduce-128.md). Four linked images serve six combinations. Azahar uses the universal image with a different local program for each region. Luma uses three separate links. The test runs the linked ARM code with synthetic services. It never opens a game, calls the real plugin framework or touches a title folder.

## Two decisions

[The dispatcher](../../../integrations/valor-flattened-terrain/dispatcher.cpp) compares the title, text size and sixteen words in the program text before calling constructors. The selected profile receives the early patch call. The dispatcher repeats identification before calling its regional main. A rejected profile cannot reenter through a second startup call.

| Control in each linked profile | Observed state |
| --- | --- |
| Main before patch | Still cold |
| Four wrong titles, two wrong sizes, sixteen individual word changes | Rejected before regional initialization. No hooks, menu or status file |
| Normal patch then a changed title, size or last fingerprint | Rejected at the second check. Eight early registrations remain in the model |
| Normal selection, one menu pass, exit, repeated entry | Done. No duplicate startup requests |

The universal image contains code for several regions. The tests verify the chosen descriptor, its initializer sequence, the regional storage range, the exact regional callback and when it is requested. All 15 Japanese or 13 Western initializer entries run once. Through exit the framework model records 122 Japanese or 119 Western destructor registrations. Those are registrations. The harness does not run an operating-system shutdown.

## Where the counts come from

| Per linked profile | JPN | USA | EUR |
| --- | ---: | ---: | ---: |
| Early damage hooks | 8 | 8 | 8 |
| Menu-stage registrations | 268 | 265 | 265 |
| Distinct active sites | 276 | 273 | 273 |
| Scoped launch word observations including identity | 1,781 | 1,817 | 1,817 |
| Additional cold word changes | 1,765 | 1,801 | 1,801 |
| SDK refusals at one selected site | 276 | 273 | 273 |
| Total individual failure trials, excluding identity and service controls | 2,041 | 2,074 | 2,074 |

The [release table](../../regional/release-hooks.tsv) has 281 unique primary names in the union across regions. Eight are Japanese only and five are Western only. The 822 regional sites are counted once per region. A second callback for a wrapped function does not take another site. The model checks that extra callback explicitly. It allocates synthetic 12-byte slots to model the plugin reading back a redirect. The stock mapping is non-executable in this harness. Successful registration cannot establish that any redirected game instruction executes correctly.

## Memory decisions

Apply the [static release formula](../../../docs/reproduce-128.md) first. Luma has a 5 MiB block. Its Japanese image has only 4,096 bytes above the required floor. Both Western links have 12,288 bytes above it. The 10 MiB universal Azahar layout has 3,710,976 bytes above it. Recalculate for every link. The figures give no live heap high-water mark.

Separately, the model supplies fourteen page queries on the normal route. A failed primary call can succeed through the alternate service. Codes 35, 36, 38 and 56 in the four failing service or page-state cases leave all eight early sites absent. The later hooks still register. A read-only result or one of five atlas and cache failures gives a software reason of 39 or 60–64. In this set the upper hook alone is absent, seven early registrations remain and the OSD model sees start and stop. The normal two-character status `01` can accompany a fallback. Inspect the separate reason.

Follow [fault isolation](isolation.md) for the reproducible matrix and [menu choices](menu.md) for actions while the guest menu is running. The [per-profile receipt](../../regional/startup.json) binds each result to its linked digest. These checks cannot validate SD timing, service permissions on a particular console, visible output or available memory during play.
