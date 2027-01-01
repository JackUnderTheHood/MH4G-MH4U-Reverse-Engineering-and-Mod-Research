# Entry points outside the original Japanese listing

Type registration and the read-only method pointers provide a second way to find starts. Keep the 26,246 original IDs stable. A short method can sit inside a listed span without being the function named at its beginning.

The [extra Japanese starts](../../regional/type-peers.tsv) contain 170 initialization groups, 134 factories and 950 descriptor accessors. No address duplicates a starting point in the original Japanese list. Some are already present in the independent [structural survey](../../regional/README.md). These overlapping sets must not be added together.

The comparison first groups registrations by the complete sequence of labels. For a factory or an accessor it uses the returned descriptor identity and checks uniqueness separately in each program. Only after those checks does it consult the [pinned US entry list and European intervals](../../regional/cross-reference/README.md).

| Evidence beyond the type match | Extra Japanese starts |
| --- | ---: |
| US main entry and matching European interval | 210 |
| US extra entry and matching interval | 1 |
| Matching interval alone | 1,030 |
| Multiple accessors for one descriptor | 12 |
| No regional peer | 1 |

The first three lines give 1,241 triples. An interval alone cannot verify that the US address is a function start. These categories have their own column and do not change the confidence totals for the main index. Three methods return `aDemo`, seven return `aGameSys` and two return `cArea`. Their individual addresses remain unpaired. The remaining isolated accessor returns `sSaveConvert`.

## One constructor with a reference gap

`sGameControl` is a separate case within the original list. The factory transfers to `0x002AE8F8`, `0x002B6048` or `0x002B6068` depending on region. All three targets return the checked instance in a direct replay. The US address appears in the reference main table but lacks a European interval. `J12-03654` therefore remains U while the [individual observations](../../objects/system-creation.tsv) stay available.
