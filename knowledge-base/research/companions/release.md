# Count, slot and resource lifetimes

The manager keeps two 92-byte records starting at `+0x2C`, indexed by destination ordinal. A retained handle can outlive a slot pointer. Keep the reference cleanup distinct from actor disposal.

| Operation | Count | Pointers | Held references |
| --- | --- | --- | --- |
| `J12-13729` | Decreases per removed pointer | Keeps low states 1 and 2 in place | For state 3 releases four leading references and the one at record `+0x58` |
| `J12-13730` | Clears | Preserves both | Releases every nonzero entry among ten per record |
| `J12-13732` | Unchanged | Clears every exact match | No release in this helper |
| `J12-17031` | No direct repair | Asks a present manager to forget the actor | Continues actor cleanup |
| `J12-13737` | Clears | No guarantee after final release | Runs full reference cleanup and clears the singleton |

The fixture varies both states independently and includes holes. For instance a state-three actor in slot zero and a state-two actor in slot one leave slot zero empty. Slot one still points to the second actor with a count of one. An iteration over the first **count** positions would miss it.

## Actor-side effects

`J12-13733` visits both nonempty slots. The actor path changes bit ten at actor `+4` and state `+0x344`, `+0x116C` and `+0x1F94`. A pending byte of one calls the selection helper. A missing dependency or a rejected choice still clears the pending byte. With no block at work `+0x7CD` the latch at `+0xB1C` becomes one and a request with code 62 follows.

`J12-13735` visits both slots for reset. It merges `0x11` into work `+0x7D0`, resets several transient values, clears the latch and clears bits ten and eleven of all four status words. Inspect the [earlier contact evidence](../contacts/README.md) before treating the mode or flags as a successful hit. The tests capture release, service and action requests without carrying out external operations.
