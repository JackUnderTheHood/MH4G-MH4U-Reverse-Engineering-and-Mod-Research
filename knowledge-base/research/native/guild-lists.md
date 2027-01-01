# From a Guild Quest list to its native records

Three numbers can refer to the same quest. A **physical slot** counts empty rows. An **occupied ordinal** skips them. A **counter index** refers to a short display list. A separate eight-byte identity ties observations together. Substituting an ordinal for an array index can silently select the wrong quest.

Start with [the list contracts](contracts.tsv). NDF013–NDF034 describe the controller paths and three additional native helpers. NDF047–NDF049 describe the list descriptor. The [older Q22 study](../qol/07-guild-quests.md) covers the extension, while this page follows what the native program does. NDS001, NDS002 and NDS006–NDS008 identify the static and implementation evidence.

## Count and select

`J12-21018` counts the nonzero markers at record +0x129 through the pointer at descriptor +0x18. Capacity is at descriptor +0x0C and the result goes to +0x08. A record spans 0x130 bytes. The paired scan reads the second marker 0x130 bytes after the first. The routine also adjusts the cursor. The mod can rebind the two validated descriptors to longer arrays. An arbitrary descriptor that happens to have the same capacity is insufficient.

`J12-11780` controls selection, deletion and registration. Its calls include the list refresh and a separate input routine at `J12-12072`. The touch and button paths check a 64-position mask domain. `J12-11953` prepares rows and marks. The counter presentation branch in `J12-12029` consumes a count. The extension has to cover selection, display and submission together. Changing only the list capacity would leave high indices outside the old bit domain.

| Native task | Routine | Result to verify |
| --- | --- | --- |
| Find room for one temporary entry | J12-21866 | Returns a Boolean across 50 records at character +0xCA2E4. |
| Count registered room | J12-22001 | Counts empty markers across ten records at character +0xDD00. |
| Delete and compact | J12-21942 | Clears the selected 0x130-byte records, then fills gaps from later occupied slots. |
| Promote and compact | J12-21870 | Copies selected temporary rows to available registered slots, clears moved sources and compacts the temporary pool. |
| Reject duplicates | J12-21850 | Prepares the candidate, then compares eight-byte identities at +0x18 against both lists. The candidate may have changed even on failure. |
| Create a quest | J12-21901 | Fills the first empty temporary row, constructs the identity and returns the slot. A full pool returns all bits set. |

## Display and counter

`J12-17920` resolves the requested occupied ordinal. It returns the native row or zero. If the caller also provides a destination, the routine writes five bytes from +0x129, then the leading 24 bytes, then 0x108 bytes from +0x20 to destination +0x20. The gap in the source skips the identity. Use the returned record to compare identities. A packed UI buffer cannot substitute for that record.

`J12-17880` asks the earlier [native cache packer](../qol/findings.tsv) for ten physical rows. Its local display groups split at eight. The expanded journal has space for 30 registered entries and the adapter can project a different page into the ten native slots. Keep these two paging decisions separate.

## Receive and synchronize

Incoming quests use their own acceptance paths. `J12-17657` checks the candidate and searches for a free native row. `J12-17953` matches the inbox with the temporary list. Both have paths to the normalized record handler. `J12-17712` compares scratch records against both lists. The reviewed blocks in `J12-17655`, `J12-17191`, `J12-17722`, `J12-17821`, `J12-18251` and `J12-18283` cover room, pinned state, display, pages, choice and filtering. Other work in those larger functions remains outside the claim.

NDF051 records the [build limitation](../../regional/study-builds.tsv). Only the Japanese Luma comparison has the same ELF as the corresponding release for the Q22 study. The 31 hook locations were checked separately in every region. A site match does not extend a test to a different executable.

## Sparse list replay

NDF053 covers six list populations, all ten occupied ordinals plus two invalid values, with and without an output pointer. Each case checks the returned pointer and guard bytes around a synthetic buffer. Optional output receives marker bytes at +0 through +4, source +0 through +0x17 at +5, then source +0x20 through +0x127 at +0x20. Bytes +0x1D through +0x1F and the buffer tail remain unchanged. Additional runs check all 50 individual holes, no room, deletion and promotion order. See [the replay program](../../tools/replay_native.py).
