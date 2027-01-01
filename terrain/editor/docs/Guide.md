# Terrain Editor 0.12.4

Windows x64 • MH4G and MH4U • Offline field editor

## Ancestral Steppe 04 · Open ford

Open **Field layout…** and select **04**. New terrace plans use the permanent ford in 0.8.3. To revise a saved terrace plan, select **Upgrade to 0.8.3**. Save a copy to keep the earlier crossing available. Existing projects keep their saved geometry until you choose to upgrade.

Choose **View ford**. Drag the **X** divider across the stream. **Ford**, **Stream**, **East bank** and **West bank** frame the former deck, pillar and ramp. The original view still shows the bridge. The edited view has a level bed at Y −200, the stream, both low side ledges and the restored approach to 02. The bridge preview switches are hidden for this design.

Keep **Sync monster heights** enabled. Five small-monster placements in four quests used the elevated crossing. They need the matching quest files. For a standalone install, use one complete regional 0.8.3 field export on a clean overlay. For the routed Valor mod, use the matched joint package and keep its original paths. The older **Steppe081** companion in **Terrain sets** and **Frozen Seaway** still targets the raised bridge. Overlay checks reject the known ford stage in those modes.

## Dunes 02 · day and night

Re-export an existing terrain set with both versions of Dunes 02 selected. The editor removes both buried crest triggers from the fitted wall collision. The ground, exterior dunes and visible scenery retain the previous shape. Any saved height trim still applies. Test by sprinting across each former crest from both sides after starting a fresh quest.

For the Valor bundle, use the matched combined release. A standalone terrain export uses different paths and also contains shared placement data.

## Heaven’s Mount 03 vine contact

Open an existing terrain set, include Heaven’s Mount 03 and export to a fresh folder. The editor now updates the contact records for both sides of the climb together with the triangles. No extra brush step is needed. The two fighting floors and the visible vines stay in place.

For an unchanged 0.12.1 Combined set with Steppe 0.8.2 Lit04, use the single-file **Update** ZIP for the correct region and platform. Check the old **m05.arc** against the manifest and back it up first. The **Rollback** ZIP restores that same predecessor. Keep custom edits separate. A full **Mount** export includes shared actor archives, which can override changes on other maps. The repair requires no program patch. Start a fresh session to load the replacement stage.

## Quest rocks and the Area 02 approach

- **Terrain sets** keeps each supported quest rock at its original signed height above the local ground. A buried base stays buried. Hover over **Quest rocks** for the quest IDs and both heights. Each line is a placement record. Duplicate coordinates can belong to separate quest phases.
- In **Field layout**, open Ancestral Steppe 08 with **Sync monster heights** enabled. Select **Quest rocks** in the actor filter and choose **m00206** to inspect the Gargwa quest marker. The marker shows the stored location. The quest determines when the rock appears.
- To inspect the restored bank, open Steppe 04, upgrade an older terrace plan to **0.8.3** and select **02 bank**. Check the roots, the foliage above the rock and the road toward the passage. Save a separate plan to retain the old layout.
- **Steppe081** is the placement profile for both 0.8.1 and 0.8.2. The original 0.8.2 scenery change used only **m01a04.arc**. The ford also changes the shared stage and two quest archives. If other terrain sets are present, use their Combined placement files. Installing a standalone Steppe quest archive over a Combined overlay would undo changes elsewhere.
- The shipping app stages exports only. The map and quest changes in this update need no new program patch. Keep existing program mods separate.

## Automatic monster flight heights

**Edit the terrain and export as usual.** In **Terrain sets**, the **Monster transfers** readout shows the original and proposed shared flight height for the selected room. Changing **Floor offset**, undoing or reopening a plan recalculates the result. A retained height means that this room needs no patch or the available evidence does not support a shared change. The optional extra appears only for a set with at least one adjusted height.

1. Use the exact original update for the chosen region. The editor checks MH4G JPN 1.2 or MH4U USA or EUR 1.1 before writing. Under **Existing overlay**, preserve the matching companion settings. **Keep Steppe positions** adds those five rooms to the calculation. It requires the five matching Steppe maps. Use **All 32** for the full Combined set.
2. Export to a fresh folder. The normal map ZIP is still usable alone. The adjacent **Flight** folder includes a per-region text summary, JSON with support measurements and, when needed, a separate ZIP. A lighting-only Volcanic Hollow 06 export never changes flight heights. **Field layout** also calculates flight heights for the five supported Steppe terraces with **Sync monster heights** enabled. The legacy Frozen Seaway tool uses the selected grade. Unlinked brush exports leave the game program untouched.
3. Read the matching flight summary. Confirm the region, update, map package and any companion maps. Keep a backup of the existing overlay. **Back up…** covers the selected RomFS files only. Use **Check folder…** on the matching title's RomFS overlay for a read-only check of common code patch paths. Other mods may also change code at runtime.
4. The flight ZIP is optional. It holds a small **code.ips** for the update's room data table. This IPS patch is separate from the game's gathering resource of the same extension. **Stop if an existing code patch or replacement is present.** Do not overwrite or stack patches. With the game closed, use only the matching flight ZIP beside that map export. Azahar uses **load/mods/&lt;title ID&gt;/exefs/code.ips** under its active user root. Luma3DS uses **luma/titles/&lt;title ID&gt;/code.ips** under the SD root with game patching enabled.
5. Start a fresh session. Check takeoff, passage, descent, sleep, wake-up and the return trip. To compare or roll back, close the game and remove only the added file after checking its SHA-256 against the summary. If a hash differs, stop. Changing or removing the terrain also requires reviewing the flight patch.

For the full Combined set with Steppe 0.8.1 or 0.8.2 the 07 plane goes from 20000 to 18288 and 08 goes from 10000 to 9631. In Steppe 07 and 08, point to **Flight Y** for the Seltas estimate. It distinguishes the outgoing command, the hover and the incoming altitude in this room. The observed route sets its command 2000 above the shared height. Takeoff uses the higher of the shared height minus 1000 and the local floor plus 2000. The preview samples the last approach point, slot 12 in 07 or slot 1 in 08. Actual takeoff can drift from that point. Incoming travel resets Y to the destination's shared height. The tested descent aims 300 above local support.

The recorded Japanese 07 to 08 transfer held at 17288 and the return held at 8631. The other two updates passed the same isolated action tests. These estimates apply to this Seltas route with the matching optional flight table. They do not predict other actions or individual paths. Local waypoints, horizontal directions and nest positions keep the terrain package's values.

The game shares this height between species and between travel directions. The editor normally uses the median ground movement at distinct default arrivals, subject to collision, actor and mixed-level checks. Steppe 07 intentionally reduces flight above its raised plateau. Steppe 08 prioritizes the Seltas arrival, so some Gypceros and Gore Magala arrivals differ slightly more from their retail air gaps. Custom quests, individual actions, real flight paths and platform behavior need in-game testing.

## Terrain sets

Select a verified region and click **Terrain sets…**. You can also double-click a supported room or use **Open** with a **Terrain.mhset** plan. For a first look at Heaven's Mount, click **Mount only**, select **03**, press **V** and drag the divider. Use **G** to inspect the grade. In the desert, **Go to night** shows the same view after dark.

**The number selects the preview. The tick selects the export.** A preview can be excluded. The map heading toggles all its rooms. Choose **All 32**, **Mount only**, **Seaway only**, **Dunes only**, **Hollows only** or **Clear** to change the export list quickly. Choosing a different list does not discard room settings.

### Choose a layout

| Map | Included by the preset | Changes |
| --- | --- | --- |
| Heaven's Mount | 03, 05 | Join the lower and middle tiers on the 01 to 08 route. Climb the continuous vine face between the two levels. Follow the original stone approach to 08. In 05 compress the bank and level the open ground. |
| Dunes, day | 02, 03, 04, 05, 10 | Level the large central dune. Fit the outer sand and ruins to the new rim. Keep the coastal jump edges. Lower the mining shelf and cave front in 04 while retaining the high shelves and the original rise at the east climb. Reduce the grade from the nest by about 71%. Move both high banks in 10 toward the walls and widen the low basin. |
| Dunes, night | 02, 03, 04, 05, 07, 10 | Apply the same layout rules to the native night scenes. In 07, use the intact daytime cover as the reference for the pit. Day 07 is view-only. |
| Frozen Seaway | 03, 09 | Level the two central rises in 03. Fill the depressed floor in 09 and add one low jump ledge. |
| Volcanic Hollow | 01 through 09 | Level the climb approach in 01. Preserve the climbs and optional jump. Fit the dry channel in 02 to both stone banks. Keep both exit ledges in 03, level the lower deck in 04 and the web in 05, adjust shading only in 06, merge only the first shelf in 07 and restore both steps below the climb in 08. Protect the rock and hot margins in 09. |
| Sunken Hollow | 01, 03, 04, 05, 06, 07, 08, 09 | Use the corresponding layout in the shared rooms. Level 06 with an optional low jump. In 09, walk straight across the first water-side shelf. The rear bank stays elevated. |

The floor reference is a local survey point. Screenshot-derived locations are estimates. Room coordinates do not transfer directly across an exit. Each layout rebuilds the appropriate surfaces, collision, supported placements and route records together.

### Explore Heaven's Mount

- **1** or **Lower** frames the lower arena. **2** or **Upper** frames the higher ground. Press **F** to return to the wide view.
- In 03, press **3** or **Vines** repeatedly to see the full ridge, west end, bend, east end and crest. **Shift + 3** goes back. Both original vine sectors and the rock between them now form a single climb across the accessible face. The perimeter still closes at either end. In 05, **3** visits the two step views.
- Press **4** or **Pass to 08** in 03. Use **V** to compare the same landmark with the original. Follow the grade from the flat arena to the exit and inspect its arrival in reverse. The stone path, slope and threshold move together. The gaps between the distant stepping stones also exist in the original. The solid preview background does not show the game's sky.
- In 03 the split bar measures horizontal combat area inside the three ground entry lines. The side shelf joins the lower level at Y 2500. The upper level is at Y 3900. The 04 high route and the isolated mining shelf remain separate. The bar excludes their surfaces and the approaches beyond the entry lines.
- In 05 the bar shows how much of the original stepped bank remains west of X 2850. The low ground is at Y -340. The step drops retain their original heights. The eastern passage and the rear access strip are excluded from the percentage.
- Both layouts allow a floor offset from -100 to +100. The heights above are the defaults. The two area designs are fixed presets. Dragging vertically adjusts elevation. The coverage bar reports the resulting split.
- Use **R** to inspect the new gate positions and **I** for gathering. A scene can have high arrivals and an ordinary floor in the same vertical column. Check the vine climbs, drops, secondary contacts, moving props and lighting in the game. The preview only shows the supported static geometry.

### Inspect and adjust

- Drag left to orbit, right to look, middle to pan. Scroll to zoom. Fly with **W A S D** and **Q E**, hold **Shift** for speed. **F** frames the field and **T** looks down. Double-click a surface to inspect it.
- **B** toggles the original. **V** compares the two versions. Use **Ground**, **Walls**, **Shells**, **Camera** and **Wire** to inspect support. **P** frames the reference. **R**, **I** and **N** cycle through gates, gathering locations and ledges. Hold **Shift** to cycle backward.
- **Ctrl + left drag** vertically over the viewport to adjust the floor in 25-unit steps. Release to rebuild. **Esc** cancels the drag. **Ctrl + wheel** changes one step at a time. The slider is hidden on fixed layouts. Use **Ctrl + Z** and **Ctrl + Y** to undo or redo.
- **Link day and night settings** applies the next adjustment to the matching room. It does not change the export ticks. Night 07 has a **Day 07** reference button instead. Toggle **Stop sand drift** in both versions of 05 and night 07 to choose between the original push and the edited flow lookup. The animated assets remain in both cases.
- **One low jump ledge** adds a curved 100-unit step in supported rooms. **Adapt terrain shading** adjusts baked vertex colours. Where levelling has collapsed a tall face onto nearly horizontal ground, it also softens the old wall normals to prevent narrow dark lines. **Cavern brightness** is specific to Volcanic Hollow 08. Preview lighting is approximate. Judge the final lighting, animations and movement in the game.
- Press **L** for **Compare lighting**. Drag the divider over a seam while keeping the view still. Both halves use the edited shape. The left shows the base surface colours and the right shows the adjusted finish. **V** returns to the shape comparison. **B** shows the original. Turning on the grade overlay clears the lighting comparison.
- **Natural variation** starts at 65. Lower it for quieter colour changes or raise it for stronger local variation. It changes the finish without adding bumps or moving collision. Set it to zero to keep the automatic shade adjustment on its own. For Volcanic 06, turning off automatic lighting or setting strength to zero omits the room from the export.
- **Ctrl + S** saves the plan. **Ctrl + O** restores it. Opening a 0.10.x plan preserves its rooms and leaves new rooms unticked. A 0.10.0 plan also gets variation 65 and leaves Volcanic 06 unticked. Select the additions explicitly or click **All 32**. Save under a new name. The plan format is shared with 0.11.0. Open an earlier plan in 0.12.2 and re-export to get the continuous wall, synchronized climb contacts and the revised approach. Use the matching editor to reproduce an older layout.

### Gathering and actor support

The field contact corrections from 0.10.3 remain active in 0.12.2. Re-export a prior plan to apply them.

- **Volcanic Hollow 09** moves the low east ore interaction center 36 units toward the arena. The Powderstone pickup stays at F4. Two dry banks have extra support on the secondary collision mesh. The lava rim, boulder parts and primary collision stay in place.
- **Sunken Hollow 08** seats the conditional Rajang wall target just inside the floor. It follows the height slider. The original quest starts and the return destination in 09 keep their coordinates.
- **Sunken Hollow 01** adds support along the bend below the climb for the Gypceros family. The correction also applies with the low jump turned off.
- **Sunken Hollow 07** restores support on the east side of the lower floor. The higher route keeps its original target coordinates.
- **Volcanic Hollow 08** follows the upper layer above the paired ground sheets at the approach used by the Gravios records. The two steps under the high climb stay in place.
- **Dunes 02** adjusts the secondary surface on the inner approach to the slope. The outside rim and day and night backgrounds retain their previous geometry.

These corrections affect the interaction center, secondary collision and conditional wall target. The visible terrain keeps the 0.10.1 finish. The output folder contains the revised positions in placements.json and the ore location and collision digests in manifest.json. Test a successful mining action, movement along the wall and arrivals in the game before relying on this build.

### Stage and roll back one set

1. Select the intended rooms. Use **Check folder…** on the existing title overlay to identify the supported starting layout. Select **All 32** for a complete Combined upgrade from 0.10.0 through 0.10.3 or from 0.11 and 0.12. The standalone Mount presets from both series are also recognized. Use **Mount only** for a new standalone set. If a Combined set is already present, rebuild it with Mount included. These packages share quest00.arc, quest01.arc and em_data.arc. Mixing them can reset placements elsewhere. Return to a known baseline before switching from an unrecognized layout.
2. **Keep Steppe positions** requires the corresponding five-room Actors + Seltas installation. **Keep Seaway 0.9.0 positions** requires both earlier Seaway rooms and is available only when neither room is selected. These options preserve existing placements. They do not install the older maps.
3. Use **Back up…** with a separate destination before changing an overlay. Preserve the record of missing paths. Combined covers 41 files. An upgrade from 0.10.3 adds m05.arc, m05a03.arc and m05a05.arc. An upgrade from 0.10.0 also adds m15a06.arc. Avoid the original RomFS, application data, save, update and DLC folders as output destinations.
4. Choose one or all three verified regions and the desired platform layout. **Ctrl + E** writes a new staging folder with a portable plan, archives, manifests and placement reports. Export never installs the result. Use a single complete map ZIP for the correct title, baseline and platform. Read the adjacent INSTALL.txt. With the game closed, merge the provided tree at the indicated root. Review any optional flight ZIP separately as described above.
5. To undo, close the game and compare the current files with the exported manifest. Restore overlapping files from the backup. Remove only files matching this export that were previously absent. If any checksum differs, resolve the conflict before replacing anything. Reopen the same quest to check the baseline.

These are offline test builds. Inspect both travel directions, movement on sand, gathering, monster arrivals, combat, retreat and sleep, dynamic terrain, and lighting on the target platform.

## Earlier workspaces

### Frozen Seaway • Areas 03 and 09 (0.9.0 layouts)

The dedicated **Frozen Seaway…** window and **.mhice** plans retain the earlier layout. Use **Terrain sets…** for the revised centre and pit described above.

Select a verified MH4G JPN 1.2, MH4U USA 1.1 or MH4U EUR 1.1 source. Click **Frozen Seaway…** on the left, double-click **m04a03** or **m04a09**, or open a **.mhice** plan. This workspace has its own history. A brush project open behind it stays in memory.

### Level the two rooms

1. Select **03** or **09**. A new plan sets both rooms to 100%. In 03 the level bed uses the surface under the landing from 06 at Y 1060.361. In 09 it uses the landing from 03 at Y 2453.381. These are local coordinates.
2. Hold **Ctrl** and drag vertically with the left mouse button in the view. Drag up to level that room or down toward stock. Release for a single undoable change. Press **Esc** during the drag to cancel. You can also drag **Level floor** or hold **Ctrl** and turn the mouse wheel over the view. Each wheel step changes the selected room by five percentage points. At 100% the floor is level away from retained ledges and their short returns. Partial values blend from the original grade. Shared vertical step pairs keep their original rise.
3. Use **Next ledge**, **Next gathering site** and the route list to inspect the change. Double-click the ground to focus and measure a point. The readout shows XZ, the original and edited Y and slope, and two vertical gaps relative to the selected floor. A positive gap puts the nearest reviewed upward skin or the coarse floor shell above the primary collision. The shell has fewer triangles and can span a step return. The editor fits the interior of its faces and locks contacts shared with the other meshes. A gap alone does not identify the surface used for an action. An unavailable or distant skin shows as **n/a**. At a folded edge this local sample may differ from the visible foreground.
4. Use **Restore** to set the room to zero. The next export omits its local visual archive and retains the original room in the shared map and actor files. Restore any previously staged visual archive separately when switching sets. **Level 100%** reapplies the full fit. Neither button changes installed files.
5. Use **Save plan…** to keep both strengths, both lighting settings and the choice of actor base. **Open plan…** reloads the plan from the original resources. This first Frozen Seaway workspace exposes linked grading and shading. Free brush strokes and arbitrary topology edits remain outside these two layouts.

### Camera and inspection

| Input | Action |
|---|---|
| Left drag, right drag, middle drag | Orbit the focus, turn in place, pan |
| Ctrl + left drag, Esc | Adjust the entire room, cancel an active drag |
| Wheel, W A S D, Q E, Shift | Dolly, fly, descend or ascend, accelerate |
| F, T | Frame the field or look down |
| N, I | Visit a retained step or a gathering position |
| R, Shift+R | Next or previous entry or exit |
| X | Visit the matching side of the 03 and 09 connection |
| B | Toggle the original surface |
| V | Split the view. Drag the handle or double-click it to centre the divider |
| L | Show the original vertex colours on the edited geometry. With Split on, compare shading at identical depth |
| G | Show slope by projected ground area. Green is 0–3°, blue is 3–10° and warm colours mark steeper surfaces |
| C | Cycle the floor shell, wall shell and camera collision overlays, then return to the normal view |
| Ctrl+Z, Ctrl+Y, Ctrl+S, Ctrl+O | Undo, redo, save, open |

**Floor** and **Walls** overlay the primary collision. **Wire** shows model triangles. The slope view omits the lower safety plane and separate transition strips. Its percentage includes extended ground beyond exit triggers. Use the rendered view to inspect the actual approach. Splitting the terrain follows the height of the same focus on both sides. It does not change the plan.

**From** looks into the room. **To** looks out. A mint pin marks the arrival, a gold pin the local exit boundary or drop rim. On a walking route the dashed gold curve shows the near edge of the trigger at foot level. A cylinder centre can be behind scenery. The editor moves it by the height change at the boundary. Each arrival retains its own clearance. The two falling exits from 03 use independent rim displacements, and 03 has no arrival record from 02. **Other side** works only on the 03 and 09 link. This is a camera shortcut between separate rooms.

**Adapt ground shading** adjusts eligible vertex colours as the terrain moves. Use **Strength**, **Shadow response** and **Exposure** to tune the comparison. Normals and nearby ice formations follow the fitted surface. Weather, distant sky, material textures and native light programs stay unchanged. Compare actual light, shadows and seams in the game.

### Choose the correct overlay

- For an empty overlay with original quest and enemy archives, leave **Keep Steppe actors** off. This creates a **Stock** pack.
- With the complete Steppe 0.8.1 or 0.8.2 five-room Actors + Seltas set installed, enable it. The **Steppe081** pack reproduces the existing placement changes in the shared archives and adds the Seaway positions. Keep those six m01 map files in place.
- **Match files…** reads the selected title's existing overlay folder ending in **TITLEID/romfs**. It recognises the two reviewed five-room variants and a stock set. It changes only the plan option when the selection is unambiguous. A partial set, custom quests or existing Seaway map files require manual review. The result applies to the selected region only.
- **Back up…** reads the same kind of overlay and writes a verified copy to a new external folder you choose. It inventories all six target paths even for a single-room test. Keep **backup.json**, **previous/** when present and **RESTORE.txt** together.

Export a fresh folder outside the game and all source trees. Choose **JPN + USA + EUR** to apply one plan to three verified sources. Choose **Luma3DS** for the SD layout. Each ZIP has the correct prefix for one title. A two-room patch includes **m04.arc**, **m04a03.arc**, **m04a09.arc**, **quest00.arc**, **quest01.arc** and **em_data.arc**. The last three are whole archives. Avoid mixing them with any other quest or enemy replacements. Do not stack solo and combined room exports.

Close the game before changing the overlay. Use only your own matching pack. Extract the **load/mods** tree under the appropriate Azahar user folder or the **luma/titles** tree under the SD root with game patching enabled. Keep the original game files, updates, saves, DLC and extdata intact. Enter each room afresh and check the arrival, exit, cliffs, camera, light, gathering, actors and returns. To roll back, close the game and compare current files against the staged manifest. Stop on any unexpected hash. Restore the exact prior bytes from the backup and remove only matching patch files whose paths were originally absent.

## Automatic terrain lighting

1. Open an editable Ancestral Steppe room and raise or lower the ground, or open **Field layout…** and choose a room. **Auto lighting** starts on for new brush projects and new field plans. After an edit, the right panel counts the ground vertices it brightened and darkened. No colour change is expected on untouched or unsupported surfaces.
2. For a natural view, turn off the height tint with **H** if it is on. With the camera still, click **Preview base lighting** and **Show adapted lighting** to compare the same edited geometry. These buttons appear when RGB changed. They do not change the export. Use **B** to compare with the original terrain instead.
3. Open **Tune**. Start with **Strength** at 80% to blend the local colour match with the base. Reduce it to keep more of the old contrast. **Exposure** (−32 to +32, default 0) adjusts brightness inside the edited patch. **Local shadows** (default 65%) estimates changes in nearby cover and slope. Set it to zero for colour matching alone. Try lower exposure on bright grass and lower strength on dark soil if the transition looks washed out. **Restore defaults** resets the three values.
4. Field settings belong to each room. **Copy to checked rooms** applies the current settings to eligible rooms selected for export. Each room measures its own surroundings. Undo reverses the copy in one step. Save to keep the settings. To export with the base colours, turn **Auto lighting** off or set strength to zero. Geometry and its updated normals stay in place.
5. Pre-0.8 projects open with the new lighting pass off. Later projects retain the saved settings. The low-ground colours introduced in 07 and 08 in 0.7.8 are part of the base design. For earlier fixed designs, upgrade the geometry or switch to adjustable grading to enable the lighting pass. Save the upgraded plan under a different name. The version beside **Geometry** identifies the design.

The brush supports areas 01, 02, 03, 04, 06, 07, 08 and 09. Field plans cover the same set except 01. Only supported ground in the main model is eligible. The editor samples local materials and nearby geometry. It preserves texture images, opacity and the other model channels during the colour pass. A GLB of an adjusted brush project includes the new vertex colours. The game uses the exported ARC files.

This is a static approximation. Moving actors, time of day, additional scene objects, camera effects and game shaders can change the final appearance. Inspect actual light and shadow boundaries in the same quest from the same angle. Exporting does not install a patch.

## Ancestral Steppe field plans

1. Confirm the active region and update under **Sources…**. Use original archives. Open **Field layout…**. A new plan includes 04, 06, 07, 08 and 09. Click an area name to view it. The small checkboxes beside the names select the export set. Switching rooms may take several seconds.
2. Use the view button in each room to focus on its main change. Press **X** and drag the divider to compare. **B** switches the full viewport, **T** looks down, **H** highlights height edits and **G** shows slopes. Right drag to orbit, middle drag to pan and scroll to zoom.
3. Each **From** button moves to the corresponding arrival. Enable **Look toward the exit** and press a **To** button to look down that same path. The comparison follows the local floor height. The editor keeps the entrance geometry together wherever possible, including roadside rocks and overhead details. New floor heights can still affect sightlines, nearby objects and transitions.
4. Inspect the changes below. The upper routes in 07 and 08 intentionally require a height transition. Each named design is a fixed recipe. Turn its checkbox off to use adjustable grading in that area. Toggle **Terrace designs** to compare with the 0.6 designs. Undo restores the previous settings.
5. For adjustable grading, click a native triangle, set the radius and target Y and choose **Level** or **Protect**. Adjust **Grading** or **Clear targets**. Some edits are constrained by contacts, folds and locked arrivals. In 07, **One main climb** is an older bank alternative. Turn it off to reach the native faces below it. Use the main window's landscape brushes for continuous painting.
6. Leave **Sync monster heights** on for the new terraces. This writes three shared archives in addition to the map files. **Seltas wall targets** separately selects two targets for normal Seltas on the 07 wall. Review both options and any conflicting quest or monster mods before exporting.
7. Use **Ctrl+Z** and **Ctrl+Y** for history, **Ctrl+S** to save and **Open plan** to reopen a .mhfield. Save a new copy when changing an older recipe. **This area** limits the export to the current room. **Areas 04 + 07** selects the pair. **All seven** also includes the older grading controls for 02 and 03. The default plan leaves 02 untouched and retains the web in 09.
8. Choose **Export patches…**. Enable **All three regions** when all three original sources are registered. **Luma3DS instead of Azahar** changes the output paths. Each title gets its own ZIP and manifest. Files are staged outside the game. The editor does not install them.

| Area | Design | Manual check |
| --- | --- | --- |
| 04 | Open ford | **Stream** shows the water through the old crossing. **East bank** and **West bank** face the cleared approaches. **02 road**, **02 landing** and **02 gate** follow the raised route. **East rock** and **North path** frame the former protrusions. |
| 06 | Pool approaches | Travel from 05 and 08 toward the water. Inspect the rock banks, waterline and small opening to 10. The editor approximates water with a translucent tint. |
| 07 | North shelf | Use **Court** and **South floor** for the new shading. Check the path between 04 and 08, the climb to 05, both low steps, the rock, the gathering points and Seltas targets. |
| 08 | Low meadow | Look across **Lower field** and **West flat**. Check 03, 04 and 06 below, the single central step and the high route to 07. |
| 09 | Nest and clearing | Compare the main fighting ground under the vines. Enter the original hollow from the east. Inspect the lip, water, wall and pillar, the two drops from 05 and the upper path to 04. |

### Test the new crossing and revisit a legacy bridge

1. With 0.8.3, inspect the water and both banks from the four ford views. Turn on **Collision** and **Slope** to examine the fixed surface. In a fresh quest, cross the river lengthwise and sideways. Draw heavy attacks to the former pillar and both ends. Check for drops, leftover impacts, invisible walls and changes in water appearance. Revisit from 02 and inspect nearby gathering points. Breaking behavior and effects need a game trial.

For a historical comparison, open an existing 0.8.1 or 0.8.2 plan and leave the upgrade button untouched.

1. Use the area list to select 04. The following controls belong to the saved raised bridge.
2. Choose **Spans** for an overview or **Side** for a profile. **West ramp** faces uphill. **East end** looks across the high rock. **Channel** faces the opening below. The two original bridge pieces follow the local bridge-to-ground separation over a level bed at Y −200. The original gap between them remains.
3. Under **Bridge preview only**, clear **West span** or **East span** to hide that piece and inspect the exposed ground. Turn on **Collision** or **Slope** to inspect the same selection. **Original** keeps the native model. The checkboxes only affect the edited preview. An export from these older revisions includes both pieces and the original motion keys.
4. **02 road** faces the passage. **02 gate** looks back. **02 landing** shows the return point from 02. The road and both markers are adjusted inside 04. The default plan keeps the Area 02 map and its own coordinates intact.
5. In a manual game trial, check both ends, the gap, the river bed, and the route between 02 and 04 in both directions. If combat breaks a span, check for a fall, lingering collision, camera obstruction and access to both nearby gathering points. Check a fresh quest as well. Preview switches do not establish whether an attack triggers a break.

### Five low ledges

The low banks are separate from the bridge. Choose the five-area plan to compare the three rooms.

- In 04 and 07, **East step** and **West step** take you to the low side of the two banks. In 08, **Jump face** shows the one curved lip in the middle of the field. **Run-up** looks over its grassy back. The high approaches from 07 to 05 and 08 to 07 remain.
- The five soil lips follow the shallow arc in Area 02. Each rises 100 game units above the local low ground and tapers off at the ends.
- In 07, turn away from each drop and follow the run-up. The alternate shell and camera follow the rear slopes as in 0.7.7. Opening a 0.7.6 plan keeps the earlier slopes until you upgrade it.
- Press **R** or tick **Ledge ramps** to see the additional orange 0x7B approach triangles on the edited floor. When the overlay is off, selection follows the split surface at the lip. The wire overlay and picking change together. Neither action changes the plan or export. **G** shows grades. **T** looks down. The shape and collision records can be checked offline. Only a game test can show which action a hunter performs.
- To review the previous low platform, open a saved 0.7.8 geometry plan and leave the upgrade button untouched. **Bridge**, **Deck**, **North lip** and **South lip** show that version's fixed take-off edges.
- To compare running attacks, start behind each lip and run toward the low side. Try the middle first and then each tapered end. Approach from below as a separate test. Compare against the long native ledge in Area 02 with the same motion and weapon.

### Inspect ground shading in 07 and 08

Use textured view and turn off **G**, **H**, wire and collision overlays. In 07, look from **Court** across the base of the climb, then from **South floor** across the raised ground. In 08, use **Lower field** and **West flat** to follow the former tier through the grass to the low step. Check both bright and dark patches. The ramps, the sheltered edges of the field and the centres of the clearings should retain some contrast.

The 0.7.8 base design adjusts vertex colour on the low soil and grass with a soft transition near the entrances. Textures, collision, actors, gathering points and the high routes in these two rooms keep their 0.7.7 data. The editor estimates shading. In the same quest, compare the same direction and distance in game to judge actual brightness, material blends and moving shadows.

### Keep the nest in Area 09

Choose **09** in **Field layout…** and enable **Nest and clearing**. The preset holds the original bowl, steps around the rim, bones, water, web and upper ledge. The open ground is level at Y −344. Near the rim, 43 triangles meet the original heights. Native textures, local colour and slight visible relief break up the plane without adding physical steps. Applying a separate manual brush can change this result.

- Use **Root** and **Foot** to inspect the lower tree from opposite sides. The vine reaches below the new floor and keeps its upper attachment. The separate stone pillar remains visible.
- Use **View lower floor**, **Clearing**, **Nest** and **Rim** to inspect the two surfaces. **Pillar** and **Vines** show the column and climb. Press **T** to see the lower floor through the upper layers. Use the arrival buttons to check the routes. The two arrivals from 05 are above the room and the view shows the ground beneath them.
- Keep **Sync monster heights** enabled. The 09 design moves 133 of 152 small quest entries and 76 of 286 indexed targets. The 19 small entries and 59 targets supported by the nest remain at their original coordinates. Twelve distant script targets stay put. The inspector flags 13 indexed targets for review, five of them on both layers. None of these flags identifies an initial quest spawn.
- In the original, edited and restored versions, check the lip from inside and outside, the floor near the pillar, the two drops, the climb and the upper web. The preview shows the intact pillar. Test its changed state separately in game.

### Other field changes

Use the short view buttons in the area panel. Press **X** for the original game on one side, then move the divider. The reference view compensates for the height difference. Reload an earlier plan separately to compare against a previous edit.

- In 07, use **East cliff**, **08 passage** and **West cliff** to follow the new rock faces up from the floor. Look for gaps from the sides. Verify that the entrance stays visible from both directions. The two low ledges keep their narrowed spans. The tall route to 05 remains.
- In 08, **High wall** shows the moss below the high route. **West flat** looks along the former lower tier. **Run-up** and **Jump face** show the same low step. Its position is selected once with a fixed random seed and shared across regions. The old pair is gone.

### Monster positions

Open **Monster placements** in the right panel. Choose a category and a species or click **Next point**. **Show placement markers** displays coordinates even through other geometry. The selected point shows its Y before and after editing. Hover the details for all associated quest IDs. Press **X** to compare, then **Esc** to clear the selection.

- **Boss and invader spawns** lists candidate positions from built-in quests. Several tasks can share one point. Try Rathalos in 04 and Tigrex in 08. No selected stock quest has an initial large monster or invader record in 07 or 09. A monster can still enter either area.
- **Small actors and rocks** includes ground, platform and airborne positions. The 07 plate and the floor underneath it are measured separately. Flying insects retain their clearance. Rock placements can extend into the bed.
- **Indexed area targets** displays positions in the regional monster data. The numbers distinguish species and index. They can be approach points, air routes or other script inputs. Listing a target does not imply a monster spawns, sleeps or uses that point in the selected quest.
- **Seltas wall targets** selects indices 8 and 9 on the northern wall. Compare them against the original moving rock. The camera follows the displaced point in both axes. The quest must still test arrival, sleep, attachment and waking.

With the five designs selected, the editor checks 910 quest records and 1,087 indexed coordinates. The 0.8.1 design adjusts 1,646 of these. The record log is **placements.json** next to the regional manifest. The default build requires original **quest00.arc**, **quest01.arc** and **em_data.arc** in addition to the stage files. Supply the JPN update quests or the USA/EUR localized originals. The editor rejects modified input archives. It does not merge unrelated mods.

**Shell Y** compares the nearest alternate floor at the original and edited points. **Review floor heights** lists points with no alternate surface or where either floor is more than 100 units above the marker. A downward query that starts at Y + 100 can miss that surface. A marker can also sit under a roof. In the default plan, six such cases in 04 involve the alternate floor. Two in 06 involve the primary floor. Area 09 adds the thirteen indexed targets described above. All 21 warnings concern indexed targets. They are separate from the quest spawn list. Check their behavior in play before moving them. Version 0.7.2 refines the alternate floor on both approaches to the water in 06. Version 0.7.3 also fits the visible soil to a change of grade near two arrival targets in 08. Choose **Indexed area targets** in 08 and inspect Tigrex or Seltas at index 0.

Turning off both monster options omits all three files. The terrain-only selection is for isolation. **Actors can start below or above the terrain without the matching positions.** New five-area plans enable both options. Earlier plans keep their original settings and meshes. In an older terrace plan use **Upgrade to 0.8.3**. Select 09 and enable **Nest and clearing** to add the design. Check **Sync monster heights**. The upgrade keeps your selected rooms and switches. Use **Undo** to compare versions. In a 0.6 plan enable **Terrace designs**. Check the affected rooms, then save a new copy. This pass applies only to the five named terrace designs. Other grading, freehand edits, event scripts, downloaded quests and custom quests are outside its scope.

### Gathering positions

The synchronized plans adjust reviewed IPS records vertically. The five-room selection moves 54 of 74 records including one tutorial record. The original horizontal positions, choices, interaction dimensions and four IPL reward tables remain intact. Some records are alternatives. A marker does not guarantee a gathering site in a particular quest.

- Turn on **Show candidate sites** and click a dot or its label. Short lines connect the labels to their actual positions. Blue squares are entrances. If a view is too crowded for a label, zoom in or step through the list. **Next site** and **Previous** visit displaced sites first. Mint indicates an adjusted position, grey a retained position and amber a site to review. White marks the current focus. The right panel shows its two Y values.
- Selecting a site draws its spatial limits through the scene. The solid bottom rim is included and the dashed top rim is excluded. **Shift + left click** on the floor to compare that position with the selected record. The inspector reports horizontal distance, signed height difference and whether the sample falls within range. In split view each side uses its own coordinates. **Esc** clears the selection.
- This range is one part of the native check. Walls, the actual hunter query position, quest conditions, active records and competing points can change the result. No reward contents or spatial limits are edited.
- F identifies a fixed record, G a member of a group and T a tutorial variant. Labels are local to each area. In 04, inspect **G1.2** and **G2.3** on the level bed. Each retains its native vertical offset from its support. A 0.7.8 plan still uses the raised deck.
- In 07, check **F1 K00**, **G2.2 K00** and **G2.1 East**. The first two reference possible platform poses. The F1 reference view shows the lower pose as a hypothesis. The east lip uses the closest stock model surface because the main floor does not provide a matching support. Test the prompts, presentation and rewards on both sides of any platform change.
- In 09, **F2** moves down about 16 units. The other 14 records stay fixed, including all four sites inside the nest. The centre of **F1** lies past the edge of the intact pillar. The inspector uses a sample at X 870, Z −633 inside the original cylinder. Check F1 again if the pillar changes. Keep a copy of the region manifest. The gathering section lists coordinates, Y offsets inside IPS and the support used for each record.
- A 0.5.1 plan reopens with its original item records. Choose **Sync gathering heights** to retain the terrain and enable item placement for the plan. This is undoable. Save under a new name. For 0.5.0, the optional **Use 0.5.1 slope** button in 07 first changes the approach geometry. The older .terrain brush workflow does not perform this IPS pass.

### Camera and inspection in Field layout

| Input | Action |
| --- | --- |
| Right drag | Orbit around the focus point |
| Middle drag or Shift + right drag | Pan |
| Wheel | Zoom |
| W / S, A / D, Q / E | Fly forward or back, strafe, descend or ascend. Hold Shift for speed. |
| Click, double click, F, Esc | Inspect a face, focus it, return to that selection, clear it |
| Home / T | Frame the area / look down |
| B / X | Compare with the original / use the draggable split |
| G / H | Inspect slope / highlight changes |
| Wire, Collision, Walls, Shell layers, Camera | Inspect the model and collision layers |

Click back in the viewport after typing a height. **Focus a changed slope** cycles through sample faces in grading mode. Clear **Cutaway view** for additional scene meshes. Lighting, transparency, material blending, foliage and local platform poses are approximations.

### Choose a matching overlay

- **Ford04-Lit04** uses the 0.8.3 ford with automatic light in 04 only. This is the Steppe starting point for the multi-map ford handoff. The standalone ZIP only covers the five Steppe rooms.
- **Ford04-Lit** uses automatic light in all five rooms.
- The earlier **Native04-Lit04** upgrades the five-area 0.7.8 plan. Only 04 uses automatic lighting. The local map archives for 06, 07, 08 and 09 match that release.
- **Native04-Lit** with all five area numbers keeps automatic lighting throughout, as in 0.8.0.
- **Fields-04** without other numbers is for a clean setup. Applying it over an earlier combined map can leave shared data out of sync.
- Use the ZIP for the correct region and platform. The three regional archives are generated from their respective original files.

### Before a manual trial

**Back up overlays…** reads the chosen title's overlay RomFS. It records present and missing paths, including any selected monster and quest archives. Use an empty destination outside the game. Back up all files affected by the current and previous selections. Never overwrite original game data.

Every m01 patch shares **m01.arc**. Install one matching set with the game closed. The full five-area set has nine archives. JPN uses **data/** for six maps and two quests. USA and EUR use **loc/data/** for maps and quests. The enemy archive stays in **data/** on all three. The separate 04 test set contains five archives. Use it only with the other field overlays removed. All five of its paths also occur in the combined set. Never stack them. Remove a previous set and recover its prior files before switching. Keep INSTALL.txt, manifest.json and the backup outside the game.

Load the same built-in quest from the beginning. Observe initial monsters, arrivals, landings, attacks, pursuit and retreat. Check both directions at every gate, hunter contact, jump attacks, climbs, nearby objects, gathering prompts and rewards. Compare the native and edited approaches with the same camera. Stop on a load failure, a fall through scenery, a blocked gate, a missing prompt or a trapped actor. Verify rollback with the same conditions. Hardware and emulator observations must be recorded separately.

## Brush workflow with the 0.4.1 Steppe presets

1. Open **Steppe pack…** on the left. Click **Preview** next to **Area 02**. This grades the original ground and opens the result in the editor. The area is editable. The unsaved indicator is intentional. On a saved project use **Reset** to return to stock. On a new preset use **Ctrl+Z** to undo the whole pass.
2. Press **T**, then **G**, then **N**. This locates a changed face on the terrain. In the built-in Area 02 preset, the first stop is face 664 at X 667.8 and Z −2673.2. Its ground slope falls from 18.2° to 2.5°. Press **N** again to move to the next example. **Shift+F** frames all edits.
3. Press **X**. Slide the divider across this spot. The original is on the left and the current edit is on the right. Both use the same camera. Drag away from the line to orbit. Press **G** to see the model. **H** toggles the height overlay, orange for raised ground and blue for lowered ground. Use **X** again to return to the prior mode, or **Space** to go directly back to editing.
4. In **Slopes**, green covers up to 3°, mint up to 6°, blue up to 10°, amber up to 22° and red the steeper faces. Bright triangles touch screened points. The percentage measures the share of the fixed checked footprint at or below 10°, using projected XZ area per surface. It does not describe the entire map or predict hunter movement.
5. In combat areas, **Slope cutaway** gives checked or edited floors priority over other surfaces for both drawing and picking. This reveals ground under higher layers, especially in areas 02 and 09. Press **I** in the slope view to restore physical depth or toggle back. The textured model keeps ordinary depth. **N** adjusts the camera to see under platforms and switches to slope cutaway if clearance is too tight.
6. To start a different design, open a **Floor** row under **m01**. Use the **Mask** tool to protect points before pressing **Flatten floor**. The preset starts from original heights. Undo existing height changes or reset first. A reset also clears masks. Use **Patch assist** for further constrained brush work.

### Find the long stretch in Area 07

Open **Steppe pack… → Area 07 → Preview**. Press **T** and **G**, then press **N** twice. The second stop is face 1036 at X −816.1, Z 2454.4. Its slope changes from 11.0° to 4.7°. Press **N** twice more to see face 1107 near X −874.2, Z 3310.7. Toggle **X** and drag the divider. You can press **G** in comparison to inspect the textured model. These locations use native model coordinates. A minimap may have a different orientation.

The 0.4.1 preset joins four low-slope patches within the checked ground in 07. Their new connected footprint measures about 1.19 million square game units. The protected margins and map bounds stay in place. The preset smooths the angle between neighboring triangles as well as each triangle's slope. The five-degree limit on new edge bends is a design rule for **Flatten floor**. It does not predict hunter movement or constrain every manual edit.

Older saved projects keep their exact heights. To compare the new preset, save your design first, then use **Use preset** in the pack panel or open the untouched area and select **Flatten floor**. A preset initially uses the original heights. **Ctrl+Z** reverses it as one edit. A project reopened from disk has no prior undo history.

### Merge a map patch

Select the platform in the main window first. **Steppe pack…** starts with areas **02, 03, 04, 06, 07, 08, 09** enabled. Areas 00, 01, 05 and 10 keep their original resources in this pack. Ground is graded inside existing boundaries. Native walls, protected edges, entrances, props and camera meshes are kept. Existing jumps, climbs and the behavior of moving platforms still need manual testing.

- **Current edit** captures your active combat floor on opening the panel. **Snapshot** indicates a previously captured or loaded project. A snapshot remains unchanged when you undo the viewport. **Add projects…** loads one or more saved designs, with at most one per area. Explicit file and preset choices have priority. **Use current edit** replaces such a choice and includes the row.
- **Needs review** means the current edit fails offline staging. Hover its label for the reason. Close the panel and use **Fit to patch…**, uncheck that area or choose **Use preset**. The original design remains in the viewport. **Reset list** selects the seven presets. Review all rows before exporting. Save important work separately because row choices last only for the current session.
- **Back up…** inside the panel reads an existing overlay RomFS for the current region and copies the shared ARC plus the selected area paths to an external backup. Previously absent paths are recorded. Use this on each target profile separately.
- **Export JPN** (or the active region) stages one set. **Export all regions** needs the three verified inputs and stages three separate ZIPs. The shared project set is in **projects/**. Keep **steppe.json**, each region's **manifest.json** and **INSTALL.txt** outside the game. Open any of the staged projects with **Ctrl+O** to continue editing. Choose a new path for your working copy.
- The full pack contains **one m01.arc and seven m01aNN.arc files** in every region ZIP. A subset uses the shared archive plus only the selected visuals. The main window's export buttons always build a single area. Never install multiple m01 ZIPs together. All share the collision archive, so a later copy could discard changes made in another area.

## One area, three versions

Run **TerrainEditor.exe** on Windows x64 with .NET Framework 4.8 or 4.8.1. No terminal, Blender, debugger, emulator connection or runtime plugin is required. Use your own extracted or supported local unencrypted data.

1. Click **Sources…** to review the local profiles. On the development PC the editor can find all three. You can select the RomFS folder or unencrypted title root for each region. **Code…** matches a decompressed update image when update evidence is missing. Custom paths last for this session.
2. Pick **JPN**, **USA** or **EUR** on the left. Open **m01 → m01a01**. The three buttons choose which original data you see. Switching the preview preserves your edits, protection mask, camera, project path and undo history.
3. The default is **Free sculpt**. Press **1**. Hold left on grass to raise or right to lower. An orange or blue tint shows the resulting height change. **H** toggles the tint. The floating readout shows the largest point change in this stroke. **B** shows the original in read-only mode. Press **B** again to edit.
4. Click **Save** to choose a .terrain file. Use **Open project** to reopen it on a compatible profile. **Ctrl+S** updates an active working file. Saving a legacy or staged project initially prompts for a new file. Saved projects contain sparse ground heights and protected vertex IDs. History and brush settings last for this editing session.
5. For a constrained trial, choose **Patch assist** before painting. For a free edit, use **Fit to patch…** and carefully review the reduced and excluded points. Click **Check patch** to review the actual changed counts and local projection errors. Choose **Azahar** or **Luma3DS** at the top. **Export all 3** creates a separate ZIP for each title from one edit. Choose an empty or existing parent outside the game. The program makes a fresh output folder.
6. Use **Open folder** on the result panel. Check the title and revision. Keep the project, regions.json, per-profile manifests and instructions. Only the ZIP matching your title and platform belongs in a trial. No installation is automatic.

For a one-region workflow, use **Export JPN**, **Export USA** or **Export EUR**. That action requires only the current profile. The batch action requires all three original pairs and verified updates. It checks all profiles before writing. Missing or different inputs stop the batch and leave the project open.

| Preview | Title ID | Update | Pair beneath romfs |
| --- | --- | --- | --- |
| MH4G JPN | 000400000011D700 | 1.2 | data/m01.arc and data/m01a01.arc |
| MH4U USA | 0004000000126300 | 1.1 | loc/data/m01.arc and loc/data/m01a01.arc |
| MH4U EUR | 0004000000126100 | 1.1 | loc/data/m01.arc and loc/data/m01a01.arc |

**Open RomFS** accepts a dump root, title ID directory, RomFS folder, data folder, or supported title directory with 00040000 and 0004000e. A western archive pair alone cannot distinguish USA from EUR. Assign an ambiguous dump in **Sources…** and verify the matching update. Hover the source name for its path and evidence. A manual code match attests only to the supplied file.

## Move the camera

Press **Space** once or click **Navigate** below the viewport. Left drag orbits the pivot, right drag looks around without moving the eye, middle drag pans, and the wheel zooms toward the cursor. The bottom of the view shows yaw, pitch and range. Use **W A S D**, **Q** to descend, **E** to climb and **Shift** for faster flight. Press **Space** again or choose a brush to return to painting.

Use **Home** to recover the whole ground area, **T** to look straight down, **F** to frame the selected vertex, and **Shift + F** or **Frame edits** to find changes anywhere. Projects reopen on the changed ground. Without entering navigation, hold **Alt** and drag left to orbit or **Shift** and drag right to look around. Press Enter after typing a number to focus the viewport. Viewport shortcuts bypass IME composition locally.

## Landscaping

| Key and tool | Left button | Right button |
| --- | --- | --- |
| 1 Raise / lower | Raise | Lower |
| 2 Level | Paint toward the chosen Y. Without a sample the first hit sets it | Sample the ground at the cursor |
| 3 Smooth | Blend toward connected neighbors | Stronger smoothing |
| 4 Slope | Drag between two elevations. With an end pinned, drag the start | Pin an end point and its Y |
| 5 Step | Add a flat-topped height offset | Subtract the offset |
| 6 Ease step | Blend the ledge toward the first height and neighboring ground | Stronger blending |
| 7 Mask | Protect vertices | Release protection |
| 8 Select | Select a face and its nearest vertex | Orbit |

**Continuous** acts while held, even without cursor motion. **Rate / s** sets the maximum speed for raising, lowering and leveling. The default is 180 game units per second. A quick tap includes a short initial movement. **One stroke** applies the peak weight once to each vertex during the drag. Use the latter for a specific height delta. Steps, slopes and masks work per gesture. Release to commit, press **Esc** while painting to cancel, or undo the whole gesture at once. Losing capture or switching windows commits the part of a stroke already shown. When idle, **Esc** clears the current level sample or slope pin. Enter a numeric **Target Y** to level to an exact coordinate.

The outer solid ring shows the nominal footprint. The inner dashed ring indicates half of the falloff weight. White dots are candidate vertices, pink marks protection, and gray marks locked points. Sparse triangles can have no editable vertices inside a small brush. Increase the radius or turn on **Snap vertex**. The slope preview shows the whole affected corridor. The percentage is the signed grade along the drag.

**Free sculpt** starts enabled and works on the connected, editable ground. On m01a01, 388 of 698 ground vertices can move. The editor preserves original borders and steep edges. The default radius is 365. White points show the footprint. When nothing moves, check the message near the brush, press **1**, exit Original, increase the radius or use **V**. Keep full designs as .terrain files even when they exceed patch checks.

**Patch assist** limits new strokes to 99 screened points in m01a01 and 480 points across the seven combat areas. Mint dots show their locations. The dashed reference ring marks the old test site around vertex 410. A local contact can stop part of the footprint while other points continue. Amber shows a limit. The reported percentage refers to requested movement and can round to zero. The full geometry is checked again when the stroke ends. Earlier free edits remain intact when you switch modes.

**Fit to patch…** checks a separate copy against the originals. The dialog lists unchanged, reduced, excluded and stopped points. Choosing No preserves the edit. Yes applies the fit as one undoable edit, enables Patch assist and requests a new name at the next save. If a protected point would move or the whole result would disappear, the fit is blocked. The full export gate still applies. Rows without an Edit or Floor badge currently support inspection and extraction only.

| Action | Control |
| --- | --- |
| Radius, strength | Ctrl + wheel or [ and ], Shift + wheel |
| Snap samples and brush center to nearest face vertex | V |
| Orbit, pan, zoom to cursor | Alt + drag, middle drag, wheel |
| Look from current position | Shift + right drag |
| Fly | Focus viewport and use W A S D with Q and E for height. Shift moves faster |
| Frame selection, area, top view | F, Home, T |
| Original, split comparison, ground contours | B, X, C |
| Next change, slope view, slope cutaway | N, G, I |
| Frame edits, height colors | Shift+F, H |
| Undo, redo | Ctrl+Z, Ctrl+Y or Ctrl+Shift+Z |
| Open, save | Ctrl+O, Ctrl+S |

**g00** shows the base collision edges. Turn off **Model** to see the ground alone. Contours follow the ground mesh in game units. The current interval appears at the top left. A steep face or disconnected surface can stop a stroke. Secondary layer names are original resource suffixes. Their runtime roles remain provisional. Step tools reuse existing triangles and do not add new climb or jump behavior.

## Exact m01a01 sample

**Apply +30** replaces the current heights and masks with one reversible sample at ground vertex 410. It changes four ground, two g00-shell and 23 visual vertices. The anchor rises from Y -205.77 to -175.77 at X 579.20, Z -994.50. Use **Original** to compare. For a manual equivalent, use **Reset**, **Find test site**, **Snap vertex**, **Raise / lower**, **One stroke**, radius 245, strength 100%, falloff 1 and delta 30. Left-click the center once. For a smaller downward trial, reset, set delta 5 and right-click the center.

The editor checks the edges of each overlap between the original cam layer and the changing ground, shell and model. It keeps each sampled corner on its original side. Intersections already present in the original can move within the same edges. This is an offline geometry check. The cam layer stays unchanged. A request to lower the center by 20 with the same brush now stops early under **Patch assist**. An older project with the full drop still opens, but **Check patch** will identify the crossing. Undo the stroke if possible or reset and use a smaller change.

## Export and back up

- **Export assets** writes the original selected ARC members with identities and hashes, an edited OBJ per supported mesh, and a static surface GLB, OBJ/MTL, available color previews and mapping.json. Primary model positions use game units with Y up. Leave units and original indexing intact in external tools. Reopen .terrain brush projects or .mhfield field plans with Open project. OBJ and GLB are inspection outputs.
- **Extract all stages** writes original primary stage resources into a fresh folder. A local JPN run also included the 12 village-area packages. The source name is retained in the directory layout. Leave sufficient free space.
- Before installing, use **Check overlay folder** on the target's existing romfs directory. **Back up previous overlays** copies any existing target pair into a new external folder and records missing paths. The active files remain untouched. Do not select a base dump as the overlay folder.
- Use a separate local staging parent. The application never installs files. Keep all game-derived output private. Do not distribute the patch ZIP or extracted assets with the editor.

## Manual trial and rollback

The first target is JPN 1.2, title 000400000011D700. Test locally and offline. Close the game before changing overlays. Preserve the existing profile, other mods, saves, extdata and DLC. Avoid mixing versions. If a conflicting file exists, isolate the test in a separate profile or back it up and move it out of the active tree before proceeding. Never blindly replace an existing archive.

| Platform | Relative root for JPN map files |
| --- | --- |
| Azahar | load/mods/000400000011D700/romfs/data/ under the active user directory |
| Luma3DS | luma/titles/000400000011D700/romfs/data/ on the SD card, with game patching enabled |

For the m01a01 test copy only m01.arc and m01a01.arc as a pair. For the combat pack use only its matching ZIP. The ZIP already contains the relative tree. Keep INSTALL.txt, edit.terrain and manifest.json outside RomFS. USA and EUR have distinct title IDs and use loc/data for all stage archives. The batch exporter resolves each region separately. No translation, UI map, snake or executable file needs to be replaced for this trial.

Use the same quest, direction and camera for original, edited and restored runs. For the combat pack try Area 02 first and inspect the long slope in Area 07, the lower level in 09, entry and exit routes, jump edges, climbs and the moving surfaces in 04. Compare the untouched tilted area 05 and record any differences.

For m01a01, return to the reference site. The separate local locator image shows a yellow-grass lane, two shallow steps on the side toward 00 and a mottled rock strip near the split toward 02 and 03. Follow the dashed line to vertex 410. The edit fills a shallow dip. The locator uses local model coordinates. The game's minimap can have a different orientation.

Check hunter foot contact, walking, running, rolling, one monster crossing, the camera at low angles, an unchanged nearby surface, another area and re-entry. Stop if the game fails to load or an actor falls through. Log the region, update, profile, quest, patch hashes and observations separately for each platform.

For rollback, close the game, confirm every installed ARC still matches its patch hash in manifest.json, then remove only those matching test files. Restore any previously present files from the external backup. A previously absent file must remain absent. If a hash has changed, investigate before touching it. Restart the same quest to confirm the baseline.
