# Reading a factory binding

The [findings](findings.tsv) name the newly identified Japanese entry roles. The [full directory](../../objects/type-descriptors.tsv) also includes previously reviewed types and entries that lack an exact row in the Japanese listing. Match by full class label and region.

| Column | Meaning |
| --- | --- |
| `slot_index` and `ordinal` | Initialization slot and registration position in that slot, both zero-based |
| `initializer` and `call` | Startup target and actual direct call to the registrar |
| `instructions` | Execution count for the group, repeated on every member. Count it once per slot. |
| `descriptor` and `parent_descriptor` | Runtime descriptor cells, including a separate fallback for the root |
| `return_table` and `type_table` | Table at helper return and table after initialization |
| `factory` | Target at offset eight of the later table |
| `heap_selector` | Region-wide selector helper. The base and null routes do not require it. |
| `request` | Actual call to the synthetic allocation service, possibly in a delegated helper |
| `first_pc`, `first_offset` and `first_bytes` | First attempted store to the grant, its byte offset and width. Empty for direct null results. |

For example, `sQuest` resolves to the factory at `J12-24176`. The factory passes control to a separate initializer when granted memory. Inspect the grant path and the [quest state](../quests/state.md) separately. A registration name by itself says nothing about how the game applies quest rules.

```text
python -B knowledge-base/query.py --native-type 077F013D --json
python -B knowledge-base/query.py --trace --id J12-24176
python -B knowledge-base/query.py --trace --address 0x00CE31D4 --region jpn
```

Use the exact-region `type_sites` group to tell a factory from a shared allocator call or a first store. The `types` group in a function trace includes all registered types directly associated with that entry. Keep their roles separate.
