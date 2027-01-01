# Checking a regional entry by behavior

A Japanese address gave us a question to test. Each program then had to produce the expected result on synthetic inputs. These runs can distinguish the right start from a nearby helper even when a region uses a different number of instructions. They test part of a function's contract. They cannot certify the rest of the game.

Look up a case in [cpu.tsv](cpu.tsv) and read its claim and boundary in [findings.tsv](findings.tsv). The same run can exercise a wrapper, a nested leaf and an observed receiver. Count runs in the two receipts, once per region, instead of summing the rows of the study.

## Repeat the checks

Use a clean update program matching [the target hashes](../../../catalog/targets.json), CPython 3.12 and Unicorn 2.1.4. Run from the checkout. Use the correct region with each file.

```sh
python -B knowledge-base/tools/replay_native.py --region usa --image LOCAL-USA-CODE
python -B knowledge-base/tools/regional_probes.py --region usa --image LOCAL-USA-CODE
```

The first runner checks the [native fixtures](../../validation/native-replay.json). The second checks [additional probes](../../validation/regional-probes.json). The [binding sheet](../../regional/replay.tsv) includes entry starts, a separate internal leaf and literal values. Some bindings are only service intercepts. They receive no credit for behavior inside the service.

The guest has no file, display or hardware connection. Stock code runs in an isolated ARM11 CPU model until a bounded return to the synthetic caller. The harness checks the stack, completion and the case-specific output. The host can wire synthetic state to program globals. Guest stores normally stay in the synthetic arena. One manager test temporarily permits a single private data page and compares all 4,096 final bytes. It restores that copy on exit. No program file changes.

## Useful controls

* Put occupancy only at the other region family's offset. The count and space predicates should still see two empty lists. Populate the real locations to obtain the opposite result. [RGF203](findings.tsv) describes these paired checks.
* Swap two presets, including identical and invalid indices. Compare every byte of the 40-row span and its guards. Input 256 aliases zero in the exchange routine but fails the address lookup. Test each caller's narrowing rules separately.
* Set the two halfwords beside the action flag to the opposite value. The wrapper advances by `+0x240`. Only bit 2 of the halfword at `+0x246` drives the observed return.
* Change the guard stage, virtual identity, closing threshold and gate answer one at a time. The controlled result distinguishes a skipped query from a rejected one. It does not prove which frame a player can guard on.
* Exercise all 39 in-range ammunition inputs, then check four out-of-range controls. Input 38 maps to 41. The unsigned range check redirects 39 and the other controls to the zero result. A repeated output of zero cannot identify the original input.

### What a passing row means

A service stub can demonstrate its arguments, count and order. Its return value is an input to the experiment. A successful vertex-service call does not prove any pixel was drawn. A model request is separate from resource loading. A matching regional layout for one counter says nothing about the next object. Use the [port review](ports.md) to check where a feature actually intercepts execution.
