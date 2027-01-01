# From an actor to a pending cue

A request ID only has meaning within a table. [The original Guard Point comparison](../ring/audio.md) distinguishes the Japan weapon-specific object from the common one. In the captured case the first table did not even contain the proposed cue. Selecting another ID in that same table could not reproduce the common request.

Follow `SQF005` from R0 (event service), R1 (selector), R2 (cue) and R3 (actor). The lookup adds `0xD90` to the actor and indexes eleven pointers after another `0x64`. That makes selector 2 read `+0xDFC` and 5 read `+0xE08`. Independent dummy tables at each index reach different pending links in all three programs. This tests the slot arithmetic. The original bank identities and captured requests retain their JPN scope.

## Read the mode before using the payload

Look at `+0xD0` of the game-side service. The first free entry wins among 64 rows, 36 bytes each. The leading bytes are occupancy, hold, route and mode. R1 of each low-level writer supplies the route, R2 the resource and R3 the key. The table lists actual writes. Old data can remain elsewhere.

| Entry | Mode | Additional arguments from incoming SP | Changed parts after the flags |
| --- | ---: | --- | --- |
| `SQF001` | 1 | Vector pointer, word | XYZ, key, second word, link |
| `SQF002` | 0 | Word | Key, second word, link |
| `SQF003` | 1 | Token, vector pointer, owner | XYZ, key, token, owner, link |
| `SQF004` | 2 | Owner, short | Key, owner, short, link |
| [WPF015](../wystone_init/request.md) | 2 | Token, owner, short | Key, token, owner, short, link |

All five require a link and a free slot. On success the code stores the link before requesting retention. One sweep moves the first vacancy from index 0 through 63, fills the entire bank and repeats with a missing link.

Area gates precede the allocator. Routes 7 and 8 can pass the actor twice with a vector. Route 3 uses a service link, an area and a vector. Route 12 takes an explicit link. The route-zero calls in `SQF005` and `SQF009` do not require that comparison. See [the event consumer](../cue_events/dispatch.md) before attributing a sound, a voice or a failed reservation to a particular source.
