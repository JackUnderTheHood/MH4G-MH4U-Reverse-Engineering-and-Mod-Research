# Which object actually handles a Gunlance shell?

The [earlier Life study](../life/weapons.md) established a negative group of ordinary shells and a separate recovery test. It also associated the producer with the wrong constructor. The distinction matters when writing a hook that checks the final source.

Start at `J12-12894`, follow `J12-12940` into `J12-12873` and read the selector in the second argument. In the factory, the table begins 28 bytes from entry and uses a zero-based word index. For a successful allocation the factory calls the selected constructor, writes one byte at object `+0xFE` and registers the result in group 18. The following table uses hexadecimal selectors.

| Selector | Factory block | Allocation | Constructor | Final JPN table | What it proves |
| --- | --- | ---: | --- | --- | --- |
| `0x11` | `+0x424` | 768 | `J12-22420` | `0x00E4D3F8` | Parent created by the tested upstream request |
| `0x17` | `+0x52C` | 712 | `J12-22465` | `0x00E4D698` | Separate carrier previously labeled as that parent |
| `0x18` | `+0x558` | 768 | `J12-22472` | `0x00E4D708` | Conditional child with inherited state |

The child briefly installs the parent table. Reading only the first table store would classify it too early. The tests compare the final installed table, constructor reached, stored selector, allocation and linked update. All three programs give the same division of work, with their own addresses.

## Reproduce a wrong choice deliberately

Use [the stock CPU checks](../../tools/ordnance_probes.py). Give the three selectors the same distinct markers in request bytes four through seven. The parent reads byte six for the subtype. The separate 712-byte case uses byte five, then byte six for a different purpose. The child looks much farther ahead at `+0x18`. A null allocation must skip construction, object writes and registration.

The complete controlled path starts with a player item and a mode-one request. It allows the parent to retire with a negative vertical component. A current class of zero, one or two reaches the child, including its own first contact entry. Class three does not. Actor predicates, allocation, registration and collision services have controlled answers. The object-selection instructions are native.

**Use LF117 for the earlier final-source sample.** Its JPN type `0x0B`, subtype zero and table `0x00E4D158` remain a separate observation. These factory tests do not measure the final HP change or establish that every ordinary shell creates a child. Start with the [request](requests.md), [parent](parent.md), [exit](exit.md) and [child](child.md) records to locate a more precise hook.
