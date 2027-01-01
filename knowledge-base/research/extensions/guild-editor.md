# Q22 Guild Quest journal for editor authors

The game owns two fixed lists. Q22 keeps longer lists in a separate file. It copies the first 50 temporary and ten registered records back into the original character windows after a successful commit. An editor that only changes the extension can lose those changes on the next load. A character with the quest counter open can also have a **projected** registered window.

Use the [field table](../../formats/extensions.tsv), [reference implementation](../../tools/guild_quests.py), [bank codec](../../tools/character_journal.py) and [synthetic checks](../../../tests/test_character_journals.py) together. EXF001–EXF017 give the decisions and sources. The [original Q22 report](../qol/07-guild-quests.md) covers UI, release qualification and reported play. The [native list study](../native/guild-lists.md) distinguishes physical positions and occupied ordinals.

## Identify the right character

In the title's plugin directory use `MH4G-guild-pages-N.bin` for JPN or `MH4U-guild-pages-N.bin` for USA and EUR. N runs from 1 through 3. Keep each title and slot separate. The value inside the file is **zero based**. The title and a trusted game-save reader supply the owner and native records. These offsets refer to the runtime character object, never an absolute position in a raw save.

| Title | Slot word | 24 identity bytes | Temporary window | Registered window |
| --- | --- | --- | --- | --- |
| MH4G JPN 1.2 | +0x50 | +0x58 | +0xCA2E4 | +0xDD00 |
| MH4U USA 1.1 | +0x50 | +0x5C | +0xCA2E8 | +0xDD04 |
| MH4U EUR 1.1 | +0x50 | +0x5C | +0xCA2E8 | +0xDD04 |

The identity comparison includes all 24 bytes, including padding. Never normalize a displayed name or trust a matching slot alone. For a known rename the original service clears pending references, accepts the exact previous bytes for that slot, switches the selected header to the new bytes and publishes again. Use the previous value only in such a transaction. The algorithm does not distinguish two different people using identical slot and name bytes.

## Read one bank

All integers use little endian. The first bank starts at zero. The second starts at 39,568 (0x9A90). Both banks together occupy 79,136 bytes. A fresh file can contain just the first complete bank. There is no outer header. Offsets in the table start again at each bank.

| Offset | Type | Meaning |
| --- | --- | --- |
| +0x00 | 4 bytes | ASCII VGQ1, word 0x31514756 |
| +0x04 | u32 | Nonzero revision, independent of format version |
| +0x08 | u32 | Owner slot 0, 1 or 2 |
| +0x0C | 24 bytes | Exact owner bytes |
| +0x24 | u32 | FNV-1a over the bank, omitting this word |
| +0x28 | u32 | 0x32514E47 in the flat format |
| +0x2C | u32 | 0xCDAEB1B8, the 32-bit complement |
| +0x30 | 100 × 304 | Temporary records |
| +0x76F0 | 30 × 304 | Registered records |

Initialize the hash to 2166136261. Visit bytes in order over [0,36) followed by [40,39568). XOR each byte into the accumulator and multiply by 16777619 modulo 2^32. Do not feed four zero bytes. The checksum detects many write errors. It is no proof of origin.

1. Read both positions independently. Require an exact bank read, expected tag, slot, identity, nonzero revision and matching checksum. Skip a bad bank. If both reads say the file is absent, initialize an empty in-memory page with revision zero and previous bank index one. An existing corrupt file, a short first write without another valid copy or an I/O error needs inspection.
2. Start with the first valid bank. Prefer the other only if the unsigned 32-bit difference of its revision minus the selected revision lies in 1 through 0x7FFFFFFF. Ties and the half-range boundary retain the first. Read the winner again and revalidate it before using it.
3. Inspect the selected page words. Accept the flat pair above or legacy page numbers below 2 and 3 respectively. An unknown layout in a checksum-valid winner stops the load. The service does not roll back to an older schema because a newer schema is unfamiliar.
4. Read full **0x130-byte records**. Byte +0x129 is nonzero for an occupied row and carries the level in the tested records. +0x12A is the tested rare flag. Compare bytes [0x18,0x20) as one identity. Keep the other bytes opaque. These checks cannot validate every possible quest. Do not translate between the stored record, the 0x12E incoming payload and the counter's 0x128 cache by trimming the tail.

## Reconcile the native windows

Handle the two groups independently. A window contains 50 or ten records. A flat file normally treats the first window as active. Take occupied native records in their physical order, append occupied records from the inactive windows in order, skip identities already copied and zero the remaining rows. This imports progress recorded by the game.

Two exceptions change that procedure.

* **Full projected registration.** When all ten native rows are occupied and the flat list has more than ten registrations, find every native identity in the full list before changing any row. If all ten resolve, replace those records in place. Keep management order. With even one miss the game returns to the ordinary prefix merge. A cautious external editor should flag that situation before discarding anything. Ambiguous duplicate IDs are unsafe for automated editing.
* **Old import recovery.** On a cold flat load only, let n be the occupied native temporary count. The release checks n ≤ 20, exactly 80+n occupied stored entries, an exact match of the n native rows to the first n stored rows and FNV-1a 0x7794A4A3 over the next 80 records. It clears the second temporary window before merging. This is a repair for one abandoned historical import. Never discard arbitrary overflow after a save mismatch.

For **old page journals**, start with the two saved page indices. If the native window differs, look for the first matching window in that group. Match occupancy at each position and all bytes of occupied records. Keep the stored index if none match. Import the native window first and append dormant records as above. A nonzero legacy revision requires a successful alternating write in the flat format. If this migration fails, the service drops the loaded owner. Preserve a backup of the original pair.

## Keep counter, list and storage separate

After validating the descriptor and refreshing the list, the plugin can replace its pointer and capacity. The count at +0x08 in this **descriptor** is distinct from the slot at +0x08 in a journal. The temporary list can use four selection words. A submit must agree with the fresh count. Process marked rows in management order. Reject a duplicate registration, a 31st registration or a transfer from the registered group. Compact a copy and publish once. Keep the native normalizer for received quests.

The counter needs a manager, more than ten expanded registrations, a persisted revision, ten occupied native rows and ten valid contiguous cache slots for IDs 45100 through 45109 with step 0x128. Preserve the stock board if these checks fail. Flush changed progress before reusing a slot. Page p starts at 8p. An invalid unsigned page falls back to zero. For i from 0 to 9, copy logical row (8p+i) modulo total into native row i, clear its cache slot and run the native packer. At most eight are visible. The reported word contains total in bits 16–31, page in 8–15 and visible count in 0–7. At 30 entries the last page shows six. Never expand the native cache over the next list.

## Stage a safe change

Work on private copies with no other writer. Have a known-good backup of the game data **and** the corresponding title's journals. Read the two native windows using a reader that understands that specific game version. No code here parses, signs or writes a game save.

1. Use `load` with matching `Identity` and `Lists`. Reconcile before editing. Check migration and dirty flags. The reference editor permits only compact lists with unique occupied identities and zero-filled unused slots. It rejects unsupported suffix bytes at write time.
2. Pass a fresh snapshot to `prepare`. Recheck the file and the native owner against the initial snapshot before any real I/O. Write the **other** bank. Increase revision modulo 2^32 and skip zero. Update the checksum. A new file starts at bank zero. Avoid truncating the previous good bank.
3. Flush, close, reopen and check the revision, identity and checksum. The original service verifies the written bank before publishing its index. The reference editor also checks the entire expected byte image. Restore neither list from a pending write that failed verification.
4. Only after successful read-back apply the returned native prefixes through a compatible save workflow. The game performs these copies in memory. The next normal game save persists them separately. A power failure between these operations can leave the journal ahead of the native save. Restore a matched backup or review both snapshots before deciding which rows to keep. Two banks do not provide a single transaction across two files.

## Reproduce without player data

From the repository root run the following commands.

```text
python -B knowledge-base/tools/guild_quests.py --example
python -B tests/test_character_journals.py
```

The [expected output](../../formats/example.json) starts with six temporary and ten registered synthetic records. Selecting ordinals 5, 1 and 4 registers them in management order 1, 4, 5. The two checksums are 03572CBE and E7402E39. The second page shows five rows with ten backing indices 8, 9, 10, 11, 12, 0, 1, 2, 3 and 4. Truncating the second bank by one byte selects the first. The following example works with `knowledge-base/tools` on the Python import path.

```python
import guild_quests as g

owner = g.Identity(1, bytes(range(1, 25)))
native = g.native([g.demo_row(7)], [g.demo_row(11)])
initial = g.load(None, owner, native)
edited = initial.lists.submit((0,), promote=True)
write, prefix = g.prepare(None, initial.page, edited)
copy = write.preview()
write.verify(copy)
assert g.load(copy, owner, prefix).lists.counts == (0, 2)
```

A separate private comparison built the relevant source routines for each region and ran them on synthetic memory with mocked file and menu services. The [comparison counts](../../formats/replays.tsv) cover bank failures, selection, page migration, projection, renames and outfit conversion. This checks the modeled CPU paths. Hardware I/O, real saves, linked release identity, multiplayer and gameplay remain separate questions.
