# Damage display research

This collection documents two distinct MH4G damage-display implementations and their shared research into native combat data. The original native CRO investigation paused on November 16, 2026. The later CTRPluginFramework (CTRPF) 3GX implementation reached the P7 player release, including independently prepared MH4U ports. Both implementations intercept the same Japanese contribution path and require a single hook owner.

| Report | Coverage |
| --- | --- |
| [Damage arithmetic and HP](damage-arithmetic.md) | Resolver, affinity, sharpness, target defense, accumulation, ledger, and measured HP differences |
| [Source recognition and event ownership](source-recognition.md) | Hit records, physical and elemental hitzones, projectiles, companions, barrels, status and monster contacts |
| [Native CRO research](native-cro.md) | Ammo HUD, fonts, loader/publication, resource ownership, fixed and animated prototypes, diagnostic progression and the R380 stopping point |
| [3GX rendering and lifecycle](plugin-rendering.md) | CPU framebuffer experiment, native upper-screen drawing and projection, GX/P3D, cache and buffer lifetimes |
| [P7 performance and regional evidence](p7-validation.md) | Host and guest timing, field comparisons, regional address qualification, startup conflict and release acceptance |
| [Findings](findings.tsv) | Searchable individual claims, addresses, layouts, methods, scope and limitations |
| [Sources](sources.tsv) | SHA-256 identifiers of reviewed saved reports and author/source artifacts |

Each `DS` identifier refers to the exact source artifact in `sources.tsv`. Evidence classifications in the findings index are A (confirmed within the specified method and build), B (strong inference), C (candidate), U (unknown), and X (disproved). A static branch or an offline linked replay has a different meaning from a live stop, player-reported observation, GPU completion, or console acceptance. The reports distinguish these explicitly. Addresses are virtual addresses in the named program image unless identified as module-local or historical patch addresses. Heap pointers in historical recordings are deliberately omitted.

This is an original synthesis of saved work. No new game operation, rebuild, installation, binary distribution, debugger connection, or external lookup was undertaken for this collection.
