# Roster counters and the group-eleven notice

## Releasing a counted row

Find the first matching raw species among four five-byte rows at manager `+0x338`. The four bytes after each species are counters. If a row exists and state `+0x7A67` differs from 255, decrease the selected counter by one, narrow to a byte, test the signed result and clamp a negative value to zero. Replace the actor's index with 255.

An initial counter of 128 becomes 127. A value of 129 becomes zero. The replay uses 0, 1, 7, 128, 129 and 255. The slot index must already be valid. A guard for the single value 255 cannot establish that an arbitrary input is in bounds.

## Selecting the notice

Group eleven action eight selects reason six. The other tested actions select five after a positive class check or one after a miss. The class table covers 44 entries. The gate at `J12-13440` blocks a notice when bit three of `+0x1B4` is set unless the caller supplies the override, here handover stage five.

Read the eight-byte interval at manager `+0x1360` before and after the call. It includes the key, handoff byte, a detail, reason, lane and optional value. Byte five remains unchanged. A successful quest lookup replaces byte seven from row offset six. A miss leaves the previous byte there. The event service receives the containing record at manager `+0x350` with selector one.

## The two quest lists

`J12-13946` accepts lanes zero, one and two. For keys below 10000, search five rows at quest manager `+0xAC90`. Otherwise use base `+0x8058` plus 2048 times the lane and read the signed count at `+0x9858` plus four times the lane. Both lists advance sixteen bytes. The tested offsets agree across the regions. Test equality at 10000 separately from 9999.

These are live memory views. They do not specify the layout of saved quest records or authorize editing them.
