# Native HUD and render engine research

These studies follow the Japanese MH4G v1.2 native renderer investigation from the first independent text unit to the fixed-number display and its later animated-bank experiments. They preserve the sequence in which renderer assumptions were established, falsified and revised. The [damage-display research](../damage/README.md) covers the combat-value semantics and later plugin release separately.

| Study | Coverage |
| --- | --- |
| [Text objects and ownership](hud-ownership.md) | Native owner, text and context lifecycle, shader/font holds, renderer registries, independent storage, failure and closure |
| [Producer and published entry list](producer-consumer.md) | Q construction, command and entry arenas, descriptor pairs, native finalization, publication, fetch, preparation and address mapping |
| [Command consumer and output](consumer-packets.md) | BDD248 selected units, input provenance, compressed records, packet control flow, output accounting, service boundaries and sample-specific native observations |
| [Glyph records and shader input](glyph-shader.md) | ACFEF8 records, multiplier provenance, shader extraction, attribute/boolean joins, target and visibility boundaries |
| [First visible numbers](visible-numbers.md) | Early admission failures, controlled position changes, flicker, copy rotation, accepted fixed and single-event baselines |
| [Sealed animation backing](animation-bank.md) | Delayed-consumption tests, native start/count, allocation and finish policy, immutable backing ownership |
| [Findings](findings.tsv) | Individual function, block, object, field, experiment and correction claims |
| [Sources](sources.tsv) | Reviewed saved documents identified by SHA-256 |

All absolute program addresses are scoped to MH4G JPN v1.2 unless a different scope is specifically stated. Named roots correspond to the documented local call contract, and identical offsets at different roots carry independent meanings. An A grade confirms the exact claim within its named method. B is a strong inference, C a candidate, U an open question and X a rejected interpretation. Static code analysis, archived offline ARM execution, captured native CPU state, operator-reported screen behavior and physical GPU completion establish different facts. Recorded runtime object addresses expire when the instance changes.

The studies are original syntheses of saved evidence. TS identifiers map to the individual files in `sources.tsv`. No binary or resource files are required to read them.
