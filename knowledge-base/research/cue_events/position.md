# A distance test and an attachment can use different positions

The controlled mode-two request carries its actor in two words. `CUF001` can take the first location from actor `+0xE0` when the remap says 255. This is the input varied in [the 12,000-unit test](dispatch.md).

When the route passes, `CUF016` uses the virtual method at `+0x54` with the owner and slot. The provider returns an object. XYZ at its `+0x30` reaches the command at `+0x14`. The test holds this at 5, 4, 3 while changing the earlier location. Owner and slot follow at `+0x20` and `+0x24`. The later [publication check](../audio_publish/queues.md) can clear the owner. A voice with a current provider can [refresh its own position](../audio_publish/output.md).

## Listener selection

Read `+0x9310` on the engine. Listener position begins at `+0x9110` plus 144 times the index. The view begins 16 bytes later. With the test identity matrix and position at the origin, the code for negative X is 0, negative Z is 1024, positive X is 2048 and positive Z is 3072. The zero vector produced 1024. Each direction was tested at three heights.

`CUF019` takes a mode, table index and point. Its two stack arguments specify listener and output convention. Four listeners are admitted. A missing curve table can give linear unity. A listener number of four takes an earlier zero path. Resolve that distinction before diagnosing a silent request.
