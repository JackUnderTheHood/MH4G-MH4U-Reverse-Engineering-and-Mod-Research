# How a port helps identify a stock entry

Read [the reviewed subset](sites.tsv) alongside [the hook map](../../regional/hook-map.tsv). An ID in the hook column names a specific site in a studied port. The stock functions are identified independently of the implementation's choice of a patch site.

For each region we first walked from candidate entries and retained all paths that can reach the recorded instruction. A shared instruction may have several possible owners. For this subset we required a single surveyed starting point in each build and a matching normalized instruction at the three sites. We also checked the entry evidence, path structure or ordered shared stretches, and the US entry and European interval in the pinned reference. A single patch in a long interval never establishes the purpose of the entire interval.

## The three preset events

| Indexed start | Event | Hook distance from the start in each build | Other support |
| --- | --- | ---: | --- |
| J12-18317 | Clear | +0x378 | Dispatcher caller and reset path |
| J12-18318 | Write | +0x2E0 | Dispatcher caller and write path |
| J12-18319 | Move | +0x328 | Dispatcher caller and exchange path |

These distances are measurements at three individual sites. Recompute a different interception point from its own branch and register contract. The menus pass through several other decisions. See [the preset study](../native/presets.md) for the distinction between a menu path and the helper that edits the row. [Controlled tests](cpu.md) exercise the helpers separately.

## Two loops in one filter

The old entry search stopped at J12-18283. Only the first word matched in the original prefix test. The follow-up found 15 ordered windows in the same three functions. Those windows alone were too sparse. Two independently recorded filters provided a stronger test.

| Check inside the function | JPN offset | USA and EUR offset |
| --- | ---: | ---: |
| Temporary filter hook | +0x388 | +0x390 |
| Temporary row marker | +0x3A0 | +0x3A8 |
| Bound of 50 | +0x3C8 | +0x3D0 |
| Registered filter hook | +0x3D4 | +0x3DC |
| Registered row marker | +0x3E8 | +0x3F4 |
| Bound of 10 | +0x410 | +0x41C |

Both arms check the byte at row offset `+0x129` and compare identity at `+0x18`. The registered base needs an extra address operation in the Western builds. The second marker therefore moves by a different amount from its hook. This is why adding a common delta for the rest of the function would fail.

The [port evidence](findings.tsv) supports the three starts and this filtering operation. The larger function remains only partly described. The archive and [study comparisons](../../regional/study-builds.tsv) have separate provenance. A port site is evidence about the named build, and by itself says nothing about a different release binary.
