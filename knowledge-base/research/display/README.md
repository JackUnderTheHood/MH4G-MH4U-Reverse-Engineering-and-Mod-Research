# Single-screen controller presentation and HD texture research

The display project studies how MH4G and MH4U can present native menus and field information on the upper screen, using the existing game actions and contextual controller access. A second investigation measures higher-resolution texture replacement under Azahar. The two mechanisms can be enabled independently.

| Study | Main subject |
| --- | --- |
| [Native display and map](native.md) | Layout resources, native passes, map placement, target selection and touch state |
| [Input and regional presentation](controls.md) | Regional sites, stage-one controller access, upper/lower ownership, title and town pathways |
| [Projection and rendering](projection.md) | Frustum math, transfer allocations, host scaling, correction of whole-frame softness |
| [Menus and scene lifetimes](menus.md) | Equipment panes, quest counters, rank navigation, books, town and Arena |
| [Texture inventory and HD](textures.md) | Resource formats, decoding, candidate hashes, mip handling, reconstruction and size |
| [Fonts and localized UI](type.md) | Glyph lookup, font rebuild, alignment, map seals and Arena lettering |
| [Evidence and candidate status](status.md) | Results from player observations, controlled tests, regional boundaries and private trials |

The [finding register](findings.tsv) indexes individual mechanisms, native locations, object offsets, results and remaining questions. Its [source register](sources.tsv) identifies reviewed private reports and profiles by SHA-256. Source IDs in the studies refer to those records.

## Evidence

A marks a directly checked structural relationship or a narrow, controlled result. B identifies a static inference or restricted fixture result. C is a bounded report from play or a measurement of supplied footage. U identifies an open question. X records an invalidated proposition. Grades apply to individual claims. Native addresses refer to an identified update. A patch site may be a single instruction within a routine. Comparisons with other titles are identified separately.

Guest execution under Unicorn uses artificial memory, services, controller samples and graphics packet storage. It can verify native arithmetic, branch behavior, state restoration and the geometry of submitted commands. Host or browser checks can establish local file handling, decoding and presentation mathematics. An emulator observation describes that particular setup and instant. Displayed pixels, physical input response, performance and hardware behavior require their own measurements. No image, game-derived asset, executable content or captured session is included in this research index.
