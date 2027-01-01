# Terrain and normal room-transition studies

These studies document the development of the MH4G and MH4U Terrain Editor and the Flattened Terrain maps through Meadow 0.12.8. The release and editor revisions are separate identities. The maps preserve native room changes and room-local coordinate systems.

| Study | Main subject |
| --- | --- |
| [Resource structures and collision queries](formats.md) | ARC, MOD, materials, SBC, spatial indices and native layer registration |
| [Ground, steps, walls and crossings](geometry.md) | Deformation experiments, grade measurement, contact, jump lips, bridge and ford, climb, pond |
| [Room travel and actor placement](placements.md) | SIS exits, arrivals and camera zones, IPS, EMD, quest spawn tables, return and flight coordinates |
| [Scene shading and material corrections](lighting.md) | Normal transport, colour, UV and material ownership, controlled previews and Meadow |
| [Editor and reproducible terrain authoring](authoring.md) | Versioned plans, editing, source identity, validations and transfer history |
| [Regional routing and quest lifecycle](runtime.md) | Region profiles, private file selection, resource guards, VFT1 records and reversibility |

The [finding register](findings.tsv) identifies individual native sites, fields, format contracts, controlled results and corrections. The [source register](sources.tsv) associates stable source IDs with SHA-256 digests. The sources include surviving private research reports and migrated source. References in the studies use those IDs.

Each finding is graded independently. A indicates a directly established structure or a bounded controlled replay. B indicates specific static evidence or a limited measurement. C records a player observation with its available context. U identifies a missing control or unresolved interpretation. X keeps a superseded explanation or rejected proposition. The three address columns refer to JPN 1.2, USA 1.1 and EUR 1.1 update virtual addresses. Blank cells indicate that the claim does not establish an absolute address in that region.

The CPU replays use actual selected native instructions with modeled services, allocated buffers and synthetic actor inputs. File reconstruction, decoded mesh geometry, CPU contact predicates, software pixels and player observations establish different things. Mesh contact, for example, does not establish the hunter action, the selected animation, the camera outcome or the effects of moving collision. Software lighting measurements cannot establish the game's final shade or texture response. The available tests do not establish comprehensive platform qualification.
