# Resource and extension formats

The [VBX2 and VEQ1 page layouts](../../qol/storage/README.md#save-compatibility) supplement the older extension table. Keep the storage journals with the matching character, save and equipment data.

Start with the owner's side of the boundary. The game loads native resources. The mods supply separate character journals, runtime tables and terrain edits. Equal offsets in two files do not imply a shared layout.

## Native files

| Question | Study | Data |
| --- | --- | --- |
| Which method loads or deletes a type? | [Class registration and release](../research/file-types/dispatch.md) | [Classes](dispatch.tsv), [methods and findings](roles.tsv), [reset cases](release.tsv) |
| How is an offset interpreted during a read? | [Buffering and copies](../research/file-types/streams.md) | [Shared helpers](helpers.tsv), [synthetic outcomes](streams.tsv) |
| How are archives, quests, monster commands and collision related? | [World resources](../research/file-types/world.md) | [Effective inventory](catalog.tsv), [counts](totals.tsv) |
| Which enemy program did the game request? | [Lookup rules](../research/programs/binding.md) and [file profile](../research/programs/commands.md) | [Command keys](enemy-keys.tsv), [program totals](enemy-programs.tsv), [opcode counts](enemy-codes.tsv) |
| How does the active quest select a group? | [Quest members and intros](../research/quests/intro.md) | [Group sizes and edit zones](quest-groups.tsv), [member reader](../tools/quest_members.py) |
| How do I check motion, material and texture data? | [Graphics and effects](../research/file-types/graphics.md) | [Checks and counterexamples](checks.tsv) |
| Which strings and fonts are in the Western builds? | [Layout and text](../research/file-types/text.md) | [Fields and test names](native.tsv) |
| Why can a token index lose sound entries? | [Sound containers](../research/file-types/audio.md) | [Earlier qualified edit path](../research/resources/animation.md) |

The native table has 246 file fields across 50 format labels, including the four Western program-only cases. Another 46 fields describe runtime data. Overall it distinguishes 88 bases including headers, nested rows and live objects. A named row with an empty extent has no verified fixed size. An extent is the size of the indicated structure or fixed prefix, not necessarily a complete file. Masks apply to little-endian storage. A test name joins to the corresponding signature in `checks.tsv`. Some tests deliberately retain failures. A `replay` field instead points to an isolated CPU test. `access` gives an entry to investigate. The material in that entry may establish the enclosing format without establishing a particular load or store instruction.

Use the class name and region together when joining the tables. Select a row by type key first. In `dispatch.tsv`, `member` means the key appeared inside an archive, `file` means a standalone suffix matched and `registered` means there is program evidence only. A member class may also have standalone files. A signature is a search label, sometimes a structural discriminator such as `count-8`. A blank or unclassified signature gives no format guarantee. In `roles.tsv` a shared method can appear under several classes. Its finding is counted once.

### Repeat the checks

Run from the checkout root with Python 3.12. The first two commands only need the standard library.

```sh
python -B knowledge-base/tools/resource_evidence.py
python -B -m unittest discover -s tests -p test_resource_survey.py
```

For the complete survey use your own readable base and update program containers at the paths below a private title directory. The reader checks the [six exact input hashes](inputs.tsv). It visits title contents only. It does not unpack files to disk. The survey is for these original inputs. It is not a parser for arbitrary untrusted archives.

```sh
python -B knowledge-base/tools/resource_survey.py --titles PRIVATE_TITLE_DIRECTORY
```

For the program-side tests supply the three code images through the [private configuration](../../docs/rebuilding.md) and install Unicorn 2.1.4 in the Python environment. The first command repeats every resource case. The other commands isolate an individual investigation. Replace the example names with your own paths.

```sh
python -B knowledge-base/tools/resource_evidence.py --config PRIVATE_CONFIG.json
python -B knowledge-base/tools/resource_types.py --region jpn --image JPN_CODE.bin
python -B knowledge-base/tools/resource_streams.py --region usa --image USA_CODE.bin
python -B knowledge-base/tools/resource_helpers.py --region eur --image EUR_CODE.bin
```

The two [class and stream](runs.tsv) and [helper](helper-runs.tsv) logs count 5,257 ARM invocations including construction, rejection, cleanup and direct helper controls. These do not include the separate [regional gameplay tests](../research/regions/cpu.md). The tests replace external services and heap operations. They do not start a game, make a file-backed save, exercise rendering hardware or verify sound output.

## Mod formats

| Task | Read first | Reusable checks |
| --- | --- | --- |
| Edit the Q22 journal and reconcile the native lists | [Guild Quest editor contract](../research/extensions/guild-editor.md) | [Journal codec](../tools/character_journal.py), [list editor](../tools/guild_quests.py) |
| Interpret appearance banks, item bindings and the 40-look book | [Appearance data](../research/extensions/appearance-banks.md) | [Format functions](../tools/mod_formats.py), [synthetic values](example.json) |
| Check the terrain edit layer against original members | [VFT and terrain edits](../research/extensions/terrain-edits.md) | [Verifier](../tools/check_vft.py), [release checks](terrain.tsv) |

For a reproduction of the v1.2.8 regional issue, follow [the linked callback](../research/quests/terrain-policy.md) and compare its [outcomes](../regional/terrain-policy.tsv) with the native quest code and counter. The table data and the decision to activate a stage have separate tests.

[Extension fields](extensions.tsv) and [offline comparisons](replays.tsv) cover these specific formats. The project also uses the [TM5N name transport](../research/resources/localization.md). A successful round trip checks the stated bytes and rules. It does not verify an interrupted write on a memory card.
