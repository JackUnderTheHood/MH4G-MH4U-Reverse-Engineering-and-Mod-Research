# Choose a record boundary before applying a field

Start with [extension layouts](../../formats/extensions.tsv). Each offset uses the beginning of the indicated row. A count and a stride belong to the same level. For a nested array, first locate its parent, validate the complete array span, then index the child. Never treat a file position as an already relocated pointer.

## Look banks

VLS1 has 1,164 bytes per bank. The header occupies 40 bytes. The first forty 14-byte Looks occupy 560 bytes, the second forty occupy another 560 bytes, and the initialization word occupies the final four bytes. The second group begins at +0x258. The initialization word is at +0x488. This arithmetic explains the prefix shared with VLS2.

VLS2 carries forty extra 80-byte entries beginning at +0x48C. It also carries forty 20-byte rows starting at +0x110C. The result is 5,164 bytes. Use the [migration rules](../extensions/appearance-banks.md) to distinguish remembered zero from an uninitialized weapon category. Use exact slot and name checks before revision ordering. Recheck the checksum after migration. A stock set operation can change equipment independently of a custom look.

## Reversible terrain tables

The VFT1 header has two words. Read its group count, then advance by 28 bytes plus 12 times the edit count for **each** selected group. The group starts with quest, stage and size, three identifying words and the edit count. Each triple supplies a member-relative offset, the original word and the replacement word. An offset belongs to the quest member. The triple's own +0, +4 and +8 belong to the table. Validate the full group and its membership before any change.

A 28-byte equipment record, 28-byte quest list descriptor and 28-byte VFT1 group prefix have unrelated meanings. Search by [measured owner](../../objects/extents.tsv) before searching by raw size. The [reversible examples](../extensions/terrain-edits.md) include the selection and all-word checks.

[LYF021–028 and LYF031–035](findings.tsv) · [Journal reader](../../tools/character_journal.py) · [Terrain reader](../../tools/mod_formats.py)
