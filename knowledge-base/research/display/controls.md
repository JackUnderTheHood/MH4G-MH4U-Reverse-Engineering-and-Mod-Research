# Regional presentation and contextual input

The first controller-oriented design used the Switch game's division of roles as a reference. The practical policy here is to preserve the game's normal menus, list cursors, eligibility and action handling. A touch-only input gets a contextual controller route only after a particular native object, visible affordance and action consumer are recognized. The original lower display remains available to the game and as a diagnostic surface.

## Regional sites

The checked native images are MH4G JPN v1.2 (base title 000400000011D700), MH4U USA v1.1 update 1072 (0004000000126300), and MH4U EUR v1.1 update 1040 (0004000000126100). Each adapter has a separately identified code image and expected sites. The addresses below are guest virtual addresses.

| Native site or gate | JPN | USA | EUR |
| --- | --- | --- | --- |
| Layout walk entry | 0x00AED590 | 0x00B04774 | 0x00B047C4 |
| Layout hook | 0x00AED5C0 | 0x00B047A4 | 0x00B047F4 |
| Map placement hook | 0x00B810AC | 0x00B972D8 | 0x00B97328 |
| HID hook | 0x0059E888 | 0x005B853C | 0x005B8564 |
| HUD command hook | 0x00B7D52C | 0x00B9372C | 0x00B9377C |
| Town hook | 0x009DED88 | 0x009F5A00 | 0x009F5A38 |
| Toolbar result | 0x0028E934 | 0x0029579C | 0x0029579C |
| Camera lens hook | 0x00AD8328 | 0x00AEF3A4 | 0x00AEF3F4 |
| Single touch consumer | 0x00D70A88 | 0x00D8F4E8 | 0x00D8F538 |
| Multiple touch consumer | 0x00D714FC | 0x00D8FF5C | 0x00D8FFAC |
| Native bounds check | 0x00CE625C | 0x00D03938 | 0x00D03988 |

The initial regional profiles check 164 named signatures, 152 direct call edges and 186 reserved words. Admission tests verified exact preferences, title, adjacent render ownership and 201 pinned native words. Individually changing those words, wrong title, inaccessible site or foreign owner each caused refusal for the relevant fixture. A file-level package check is an independent decision from running-code admission. The fixture checked the intended load boundary, not all possible modifications to a running process. (HS005, HS006, HS012, HS033–HS035)

## Composition

The game submits the ordinary upper view first. Recognized lower groups can follow into selected travel, menu, instruction, help and target areas. Temporary root transformations and view state are restored after each submission. The matched lower pass may omit a group only after the upper route has produced an appropriate current uniform, packet bounds and increasing queue count, with the same frame and owner. A stale or missing record, exhausted allocation or invalid group identity leaves the native lower route available. This approach separates storing a viewport value from actually queueing a drawing command.

The original stage-one page used a centered 320 × 240 logical area on the 400 × 240 upper canvas. The initial target occupied x=8–88 and y=198–232. Later wide layouts place the target above the small right-hand map. The early help clip excluded up to 23 modeled pixels after a toolbar lift of 30; the centered whole-page clip corrected that case. Registration tests across 24 modeled paths made 20,976 group lookups; static resources included 122 primary layout names and 869 universal group identities. The enlarged map suite used 141 modeled room paths and its own child allocation. None of these numbers counts successfully played missions. (HS005, HS006)

## Town input and upper map corrections

A player initially could not tell whether the enable chord worked and reported no map on X. One bounded prior JPN observation showed fresh input and enabled module while the native town had mode 2 but the derived scene classification was unknown. This motivated a clean X edge in unidentified but fresh town mode, followed by the existing native consumer checks. Competing keys, stale owner, dialogue or real touch still block this request. The revised test distinguished requesting a command from queueing a map with temporary feedback.

The next player observation established that X opened the map below and destination selection worked. A separate JPN sample identified refusal at the viewport gate. The working native setup copies the viewport into a second rectangle before the layout hook, so a check requiring that second rectangle to remain zero rejected valid work. On JPN those stores occur within 0x00AED730–0x00AED748. Independent regional code checks verified the paired fields.

The corrected path accepted the actual pair. Across 12 language/region combinations, six map groups were submitted above and none below on the complete-case model. A synthetic queue of 20 entries could accommodate the page; 19 retained it below. Without the cursor command, the original complete lower route remained available. An actual JPN screenshot of this trial showed the map and cursor above. Its additional wood, destination ribbon and extra controls were still visible, giving the next presentation work a specific target. (HS008, HS009, HS011)

## Controller ownership

The early access experiment exposed a temporary whole-controller page. Later development replaced it with contextual focus. Normal D-pad, A, B, menu and page controls generally remain native. A held ZR can explicitly select a touch-only element when an active page has verified hit nodes and a submitted outline. Controller confirmation waits for the matching upper callback. Real touch takes priority, and release clears acquisition. For certain registered field shortcuts, holding L with a direction chooses a slot; a subsequent A while L remains held can invoke the corresponding native consumer. An isolated shortcut and target initially accepted the same contact when their boxes overlapped. Consumer-scoped ownership corrected the collision, while a later physical contact retained native targeting in the fixture.

The physical control type and Hunter Arts mappings are distinct. Type 4 is the game's expansion-controller configuration. The stage-one mapping separated SELECT from START, assigned target cycling to ZL and kept ZR as chat where permitted. A left-stick Debug mapping for map zoom is a host input choice. The source comparison checked the HID Debug bit, while the guest fixture checked its logical handling. No physical stick sample was obtained. Later town work refined X/SELECT travel and retired the old ZL communication shortcut. (HS005, HS007, HS010, HS011, HS028, HS029)

## Title and character selection

A title surface contains distinct logo, choice, legal and prompt groups. Work on the title register located the table loads at 0x00BF4658, 0x00C0F914 and 0x00C0F964. The native slot selectors and row-control blocks were identified separately.

| Area | JPN | USA | EUR |
| --- | --- | --- | --- |
| Slot selector | 0x00B60230 | 0x00B778EC | 0x00B7793C |
| Direction block | 0x00B60408 | 0x00B77A5C | 0x00B77AAC |
| Pane loop | 0x005C44DC | 0x005DBD50 | 0x005DBD78 |
| Owner row offset | +0x931B8 | +0x93070 | +0x93070 |
| Pool count offset | +0x21C | +0x218 | +0x218 |

The revised upper composition keeps the three native row identities and original model preview, places slot cards on the left, then admits a recognized confirmation into the right area. An earlier title issue was ordering: 60 matched native menu selections established that the choice batches could be submitted at a priority under the logo. A narrowly matched batch can move above the logo, retaining normal and dim highlight pairs and the cached source order. Missing logo, mixed ranks or a conflicting prompt block the adjustment. The native confirmation is separate from file selection. It should remain cancellable without testing a real save transaction.

The visual references use the local MHGU footage only as a behavior and placement comparison. The executable, asset ownership and native camera behavior of the Switch title are separate concerns. (HS013–HS015)
