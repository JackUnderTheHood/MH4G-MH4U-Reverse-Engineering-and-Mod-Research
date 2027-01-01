# Native damage number performance research

This history documents independent and integrated MH4G JPN v1.2 damage-number 3GX experiments from November 26 through December 10, 2026. The subject is rendering cost, stable buffer ownership, queue pressure, and historical validation. The P7 release renderer and the damage arithmetic are covered by the [damage research](../damage/README.md), while the [adapter research](../adapter/README.md) covers shared hook ownership, audio, and integration.

| Study | Research interval |
| --- | --- |
| [GX decoding and first-use costs](gx-cost.md) | v0.0.71–v0.0.99-r3, November 26–29 |
| [Sustained use and backing retirement](retirement.md) | v1.1.4-r4 through d47, November 29–December 6 |
| [Deferred queue and resource coverage](queue.md) | QD1 through QD26, December 6–9 |
| [Host timing and later validation](host.md) | QD26 Performance series, December 9–10 |

Evidence grades in [findings.tsv](findings.tsv) are claim-specific. A records a directly checked static property or reproduced implementation result, B a bounded archival observation from the emulator, C a user report or qualified interpretation, U an unresolved hypothesis, and X a rejected or superseded claim. The method and limits columns define the exact experimental scope. Offline ARM and host fixtures were performed historically by the cited studies. This research history uses their reports and does not rerun them. An emulated P3D or host renderer callback establishes an observed software event. It cannot by itself identify actual GPU reads, physical console behavior, or the screen pixels in a particular frame. The sole physical-console observation included here concerns first-use Life Honing appearance, reported separately from emulator performance.

[sources.tsv](sources.tsv) identifies each preserved original report by a safe descriptive label and its original SHA-256. Source references in the studies identify that registry. The pages summarize and explain report results in chronological order. Historical candidate names refer to local research revisions and should not be interpreted as current release identifiers.
