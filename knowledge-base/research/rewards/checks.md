# Replaying camera and result callbacks

Run [reward_policy.py](../../tools/reward_policy.py) on the private stock images and the four rebuilt ELFs described in [the reproduction guide](../../../docs/reproduce-128.md). Each profile gets 1,579 calls. These tests use synthetic actors, UI nodes and inventory rows. They substitute the locale, text service and final audio delegates. They stop at expected return addresses and check the register frame. They do not operate an emulator or commit a save.

| Path | Calls per profile | Primary counterexample |
| --- | ---: | --- |
| Panel input | 516 | Holding a button across calls fails to create another edge |
| Target decision | 648 | A second invocation cannot reuse a consumed edge |
| Reward stage | 148 | A view belongs to its original page and owner |
| Rows, paint and reset | 74 each | A bad text binding, unsupported language or changed width must not be adopted blindly |
| Cursor move | 4 | Simultaneous directions follow the native up-first rule |
| Accept | 41 | A partially accepted page cannot branch to Finish |

## The last slot and the mixed page

The test places a single occupied cell at index 47, protects the other grid and checks the signed remainder, cue request, box bytes, appraisal count and adjacent halfwords. There is space for 150 halfwords before the appraisal count. A cursor of 149 plus one succeeds. Two more at 149 fail without consuming the cell.

A second fixture repeats four cells twelve times. Ordinary ID 1 contributes 300 units in stacks of 99, 99, 99 and 3. ID 87 takes one slot and later duplicates stay on the page. Starting with 139 appraisal rows leaves room for eleven of twelve staged items. All twelve sentinel cells stay in place. The same experiment runs on each page.

## One row can change the next lookup

Start with just the last of 1,200 rows empty. The first cell supplies ID 6 or 7. The item-history update sets a bit that J12-21785 also counts toward capacity. The next cell can then occupy zero-based row 1,200. With controls 5 and 8 the second item remains on the page. This is a synthetic interaction between two real readers and writers. Availability of such rewards in ordinary play was not established.

Compare [box semantics](box.md), [panel operations](panel.md) and [camera gates](target.md). RWF050–054 link the callbacks to [the original findings](../qol/05-quest-ui-target-rewards.md), including the earlier user observations.
