# Change one page bit or one pane

Start from the page object. Its flag helper receives page plus four. The word it updates is therefore at page plus 0x20. Only selectors zero through six are accepted. Other bits survive both set and clear.

The two pane helpers begin at different eight-byte [handle arrays](../lexicon/panes.md).

| Entry | Array | Resolved update |
| --- | --- | --- |
| `J12-25646` | +0x28 | State +0x5C bit 28 and linked +0x24 bit zero |
| `J12-25652` | +0x98 | State +0x58 bit seven |

The node in the second handle word supplies the state through node +8. For a text update the notification target comes through node +0x14 then +0x0C. For the graphical path the target comes directly from node +0x0C. An available target receives byte three at +0x12. A missing target uses a fallback call.

The [controls](../../tools/notebook_probes.py) use distinct children, set and clear requests, and both notification paths. A valid update flag alone cannot establish what appeared in the final frame.
