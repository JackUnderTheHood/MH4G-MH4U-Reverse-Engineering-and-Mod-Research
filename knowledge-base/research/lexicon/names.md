# From an equipment category to a text request

The [equipment screens](../appearance/menus.md) use the same message service as other HUD views. Follow the two words returned by [the pane lookup](panes.md). They contain the owner and node. The wrappers reverse their order when binding the request at `J12-18892`.

| Entry | Input | Bank |
| --- | --- | --- |
| `J12-11160` | Armor category 1 through 6 | 15 through 20 |
| `J12-11176` | Weapon category 7 through 20 | 27 through 40 |
| `J12-11162` | Explicit index 0 through 70 | Same index |
| `J12-11163` | Record number in R1 | 6 |
| `J12-11144` | Record number in R1 | 7 |

For equipment, R2 supplies the record number. An invalid category returns zero before touching the service. The test checks the actual selector table in each build with two different record numbers. An item category is not interchangeable with the zero-based weapon type used by combat code.

A changed resource causes a release of the previous non-null reference and a retain of a new non-null reference. Equal pointers cause neither. This entry falls through to `J12-18893`. A direct call to the latter assumes the pointers have already been installed.

The [tests](../../tools/lexicon_probes.py) separate bank selection, reference changes, row validity and child preparation. A successful request does not prove the translated text, font metrics or final appearance.
