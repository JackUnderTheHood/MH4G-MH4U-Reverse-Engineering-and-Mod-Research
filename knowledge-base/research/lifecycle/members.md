# Destruction of the embedded monster members

J12-16541 uses addresses inside the owner. Keep this path separate from the ordinary current-state lookup. The fixture puts the embedded state at owner `+0xE30`, matching the construction evidence. With arbitrary disjoint storage the arithmetic no longer describes the same objects.

| State-relative base | Count | Stride | What the check establishes |
| --- | ---: | ---: | --- |
| +0x2AE0 | 6 | 0xCB8 | Element callback order and addresses |
| +0xD48 | 2 | 0xEC8 | Same pair used by initialization and detachment |
| +0xC08 | 2 | 0x98 | The two flag bytes are at record offset five |

All three arrays are visited in reverse index order. The ARM caller enters a Thumb iterator. The replay runs that iterator with intercepted element callbacks. Its mixed-mode use is evidence for this call site. It does not turn every short label in the neighborhood into a verified entry.

The initial detach can discard a retained peer. Other work clears the state triple at `+0x57C` and an optional reference at `+0xD40`. J12-04730 at state `+0x7B00` handles a pair of references and another service call before a base loop over a vector. J12-21069 resets a header and its child. J12-19258 then enters the next owner cleanup. It checks four pointers and two embedded resource lists before transferring to a base outside this check.

Use `teardown` in [lifecycle_probes.py](../../tools/lifecycle_probes.py). It compares empty, sparse and full selections and verifies that the final transfer recovers the enclosing owner. Repeated or synthetic references are used to expose the order. The test does not run an allocator, prove exact class names or establish GPU resource residency.

The four [lifecycle studies](setup.md) share 1,028 direct CPU calls per build across 38 entries. Nested calls within those trials are not additional independent samples.
