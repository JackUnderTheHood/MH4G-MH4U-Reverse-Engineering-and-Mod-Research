# What a registered sound event proves

Use the [Wystone request](../wystone_init/request.md) for a controlled handoff. The activation code writes a pending row through the original actor lookup, area comparison and mode-two allocator. The second call to J12-04388 consumes that exact row. No script copies it into a command. The actor, provider and cue table are synthetic, with a separate placeholder for the effect service.

Before reproducing the handoff, initialize the event service. State zero at `+0xCB` initializes all 64 pending and 64 active rows, advances to state one and clears the token counter. It makes no release requests in this test. A later [release sweep](../actor_audio/release.md) has different ownership requirements.

## Admission order

1. For a present owner, require low bits one or two at owner `+4`. Rejection clears the pending row even with its hold byte set.
2. A held, valid row can stay pending. Otherwise service state one at `+0x12` discards the row before normal dispatch.
3. Resolve the cue and its attributes. Attribute four equal to one forces token `0xFFFFFFFF`. Two uses the service byte at `+0xCC` and increments it. Zero keeps the incoming token unless it is `-2`, which uses the same counter. The test covers the wrap at 255.
4. Dispatch by mode and maintain the active list. See [where the location comes from](position.md) and [which command a parameter uses](attributes.md).

With cue 425, route 7, mode 2, a local owner, matching area, a missing position remap and the test listener at the origin, 11,999 permits a primary gain command followed by a kind-one attachment. At 12,000 this path rejects the event before those two commands. Both runs release the pending link. This is a synthetic boundary for one branch. Attribute nine, scene and other modes can change the route.

## Two counterexamples

The nonpositional test queues two identical rows. Both reserve a command. Only one active entry remains for the same request pointer, key and token. Changing just the token yields a second active row.

A full ring can also leave one active entry with **no new command**. The retain count separates the link held by that active row from one held by a command. Publication and [worker consumption](../audio_publish/queues.md) need separate checks. None of these tests establish audible output.
