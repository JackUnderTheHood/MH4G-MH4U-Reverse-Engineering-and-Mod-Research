# From a quest member to an intro request

The [manager](state.md) holds both a current code and a resource pointer. The intro can depend on each. Compare the code **and** the selected member before attributing a missing scene to the input hook.

## Reading a numbered v005 member

Use the [bounded reader](../../tools/quest_members.py) on the uncompressed member. The two numbered archives contain 207 and 301 members in each program's effective files. Check the type, a first word of 0xA0 and the v005 signature. The low half at +0xC0 is the quest number. The stage byte is at +0xC4. Read integers little-endian. This reader handles the measured stock profile, with no claim about every downloadable quest.

| Field | Base | Rule |
| --- | --- | --- |
| +0x64 | Current resource | Follow this pointer once to get the byte base |
| +0x28 | Member | Word offset to the large-group directory |
| +0x2C | Member | Word offset to the small-phase section. Used as a lower bound here |
| +0x30 | Member | Word offset to the invasion section. Stop the directory before this point |
| +0x8C | Member | Signed byte used by the secondary intro selector |
| 4 times the selected index | Directory | Nonzero offsets resolve from the member, never from this cell |
| +0x00, +0x28 | Selected group | First two species words. Check the full all-ones terminator before taking the low half |

The test for a selected index below five in J12-14007 does **not** prove there are five on-disk offsets. Stop at the first zero. Validate word alignment, strictly increasing group starts, the next group boundary and the end marker inside each group. An empty group has a terminator in its first position. Only advance by 40 bytes when another complete row fits. Some spans include additional space beyond the terminator. Do not infer a further row from that space. See J12-01066 and J12-01075, QNF020–023 and [ordinary actor positions](../maps/placements.md).

Per region, 486 directories have one group, five have two, fifteen have three and two have four. The 549 groups split into 131 empty, 311 single and 107 double. Values of +0x8C are zero in 271 members, one in 206 and two in 31. All three regions agree on the member numbers, stage, gate, lane counts and the sequence of VFT edit zones for each quest. Their absolute byte positions can differ. Only 176 out of 4,276 edits in each pair reach the ordinary large rows. The [group census](../../formats/quest-groups.tsv) separates these from 3,966 earlier edits and 134 edits at or after the upper section boundary. This test alone assigns no more specific meaning to those 4,100 edits.

## What the intro code consumes

J12-01458 initializes work slots and reads the session byte at +0xCB8. A value of two or 255 takes the tested early exit. Zero and one reach the quest code. J12-01461 checks the secondary slot at work +0x3C. For the tested nonzero session mode it accepts unsigned codes up to 9999. Stages 17, 18 and 19 can request a descriptor directly. For stages 1 through 5 and 15, J12-13775 must give zero. An absent resource also gives zero. A non-null resource requires a valid backing pointer.

J12-01478 takes the full code in R1, then sends its low half through these tests.

| Native ID | Range at that helper |
| --- | --- |
| J12-13823 | 1, or 10000 through 19999 |
| J12-13822 | 60000 through 60999 |
| J12-13960 | Greater than 62000 |

The helpers compare unsigned input. J12-13814 covers the separate low range for the stage helper. For a qualifying high group, the member selector J12-14007 considers lanes zero and one. The species 46 fixture reaches the first slot at +0x24, sets the work indicator at +0x16 and returns 46. An absent member, selector five and an all-ones first species are negative controls. Do not extrapolate to every species or quest.

J12-01471 answers whether the caller should skip a descriptor request. Session +0xD72 nonzero bypasses that veto. Otherwise the grouped route recognizes 11024 and 11038 and has a key 2251 exception involving J12-14045. On the ordinary route J12-21760 reads one bit using the descriptor key. Word zero starts at owner +0xCA0C on JPN and +0xCA10 in both Western programs. A nonnegative key selects word floor(key / 32) and bit key modulo 32. Its full capacity and on-disk representation remain unknown.

The integrated CPU case sets code 102 or 11023, with the other code beside it. It varies the descriptor bit and session bypass. Only final submission is intercepted. With 102, bit 1454 set and no bypass, there is no request. A clear bit or bypass admits the request. With 11023 and the supplied group, the species path wins. Check work +0x15 and the session mirror +0xCBF. A later marker clear can leave a prior submit in the trace. This is upstream of [Q16 skip input](../qol/05-quest-ui-target-rewards.md) and leaves scene playback and sound untested.

## Reproduce the file comparison

```text
python -B knowledge-base/tools/quest_members.py --titles TITLE_DIRECTORY --packages ZIP1 ZIP2 ZIP3 ZIP4 ZIP5 ZIP6
```

Supply the effective private titles and the six standalone [reference packages](../../regional/packages-128.tsv) in any order. The tool checks archive hashes, table hashes, both target variants and the effect on the group layout. It exports no member bytes. Use [the stock replay](state.md) for the native code and [the callback tests](terrain-policy.md) for the plugin decision.
