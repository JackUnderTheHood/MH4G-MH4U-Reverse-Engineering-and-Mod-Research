# Look up monster methods by family

Use [the selector table](../../data-tables/ai/species.tsv) for raw IDs and the original confidence in each name. A selector, a resource key and a constructor family are different identifiers. For example, raw IDs 1 through 6 share family 001. A difference in one species' command data does not need a new constructor.

1. Look up the family in [enemy-families.tsv](../../regional/enemy-families.tsv). The row includes its raw selectors, historical Japanese function ID, case count, allocation size and all three constructor and method table addresses.
2. In [enemy-methods.tsv](../../regional/enemy-methods.tsv), filter the semicolon-separated family numbers. An empty indexed start means the Japanese identity is outside the historical list of starts. Preserve that exact address. Do not round down to a nearby entry.
3. Use the reviewed labels below for orientation. Recheck the actual caller, signature and state before using any method. The remaining target groups retain only address associations, family membership and counts.

| Offset | Earlier call-site role | Distinct targets per region |
| --- | --- | ---: |
| +0x0B0 | Action execution | 56 |
| +0x0BC | Notification | 56 |
| +0x0C0 | Update | 48 |
| +0x0CC | Query | 55 |
| +0x108 | [Departure decision](../ecology/decisions.md) | 33 |

## Compare identities

The 124 raw selectors use 68 case destinations, including shared success branches. The 56 constructors install distinct family tables. A fixed 97-word survey recovers 4,760 nonzero method references and 672 null positions. Its width matches the earlier [survey](../../data-tables/ai/vtable-slots.tsv). It is not a measured class size. The new index groups the nonzero targets into 1,273 address triples instead of reproducing the full table order.

Of those triples, 582 match a Japanese inventory start. Their regional partners agree with the previous comparison. Another 691 have different starts. The separate broad program scans include 1,154 of the 1,273 addresses in each title. The extra 119 per title are visible through the constructor-selected table even when a short run between nulls does not pass the broad scanner's filter.

A regional method pointer proves where this table points. It does not establish everything a target does. For example, a shared departure helper may be called from a species method conditional on the action. See FCF013–014 and FCF021–076. Run [the probe](../../tools/family_probes.py) with no arguments to check the retained references or with `--config` and private programs to repeat the construction tests.
