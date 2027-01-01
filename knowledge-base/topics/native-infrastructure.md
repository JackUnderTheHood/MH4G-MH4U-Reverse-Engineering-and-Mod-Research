# Native infrastructure

Topic ID `kb.topic.native-infrastructure`. [Functions](../indexes/functions.tsv) · [Objects](../indexes/objects.tsv) · [Fields](../indexes/fields.tsv) · [Regional aliases](../indexes/regional.tsv)

These notes cover how to find a player, monster or weapon state, and how to tell which object owns a value. The address alone can be misleading. For example, [the HUD and active hunter](../../qol/features/regional-fixes.md) can point to different objects.

## What carries over between versions?

- **A · Regional addresses.** The team checked 13 mappings across JPN v1.2, USA v1.1 and EUR v1.1. Each tells you where to look for a specific function or field. Verify the calling convention, live registers, return path and object layout separately (`EV-PORT-USA-001`, `EV-PORT-EUR-001`, `EV-PORT-USA-002`, `EV-PORT-EUR-002`, `EV-SOL-P0-CAVE-001`).
- **A · Where to keep a timer.** The old GP and Life patches share a code cave. Storing a changing timer there failed on a 3DS because the game could execute the page but could not write to it. The regional fixes use writable storage. The tests cover the reported hardware scenarios (`EV-SOL-P0-CAVE-001`, `EV-LUMA-001`, `EV-HW-USA-001`, `EV-HW-EUR-001`).
- **B/U · Timing.** The Life timer updates only while active. The September 12 review did not find what normally calls the numeric clock code. Its units, frequency, scene owner and behavior during pauses or speed changes remain open (`EV-KB-DAMAGE-CLOCK-BOUNDARY-110`, `EV-KB-DAMAGE-TIME-CONTRACT-104`).

Stable object identities include `mh4.obj.player`, `mh4.obj.weapon_state`, `mh4.obj.scheduler` and the Monster AI object family. Object addresses captured in one session may be useful for that session, while an object identity spans only its verified lifetime and generation. Equal offsets on unrelated bases can belong to unrelated fields.

## How to check a new version

1. Identify the region, game update and exact program. A fixed address difference between regions can work for one function and fail for the next.
2. Identify who owns a field and how long it stays valid. An absolute address, a field offset and a pointer from a running session are different kinds of evidence.
3. Before relying on a hook, check the instructions it replaces, flags, registers, branch conditions, next instruction and nested calls.
4. Check where the code can write. Verify permissions and test the actual component on its target platform.
5. If the game replaces a player or scheduler object, discard observations about the old instance. A new object may reuse the same address.

Even a read-only observer in frequently called code can affect timing. A successful Azahar test covers the tested emulator setup. A 3DS needs its own check.

**Sources**

Maintained build and field catalog, Phase 2 cave/timer analysis, October Monster AI corrections and September clock-body review. See [open research](open-research.md) and [component bridges](component-bridges.md).
