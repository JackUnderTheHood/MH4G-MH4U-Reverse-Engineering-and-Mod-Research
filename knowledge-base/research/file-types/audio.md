# Sound resource directories and lifetimes

This study concerns containers, references and buffer ownership. It provides no sound data. Use [catalog.tsv](../../formats/catalog.tsv) for regional populations, [dispatch.tsv](../../formats/dispatch.tsv) for the class methods and [checks.tsv](../../formats/checks.tsv) for the counterexamples. All field positions below are decimal bytes.

## Start with the request

* SREQ uses version 8. The 92-byte rows start at 16 and stop at the position in word 12.
* STRQ uses suffix `.stq` and version 34. Two counts describe a 36-byte directory at 24 and a following 100-byte table. The first words of the directory rows point past the fixed tables. The layout alone cannot tell you which track plays.
* SNDB uses suffix `.sbk` and version 11. The group count at 8 fits 12-byte groups at 20. Their second words are within the bound at 12. Treating the third word as an additive length fails in 164 Japanese banks and 423 banks per Western build. The [selection replay](../sound/banks.md) identifies the third word as total weight. The actual group count of samples comes from bits 17 through 26 in the first word. Both the original length counterexample and its resolution are indexed under AUF120.
* SES version 0x20120623 has an eight-byte directory at 16. The second word of each row points to the next record. The span is 88 plus 16 times the byte at record +5. A fixed 104-byte stride loses alignment after a variable row.

## Motion and event bindings

MSS version 0x20120123 has a 512-element u16 index starting at 16. A value of 0xFFFF is absent. Mask the word at 8 to 24 bits for the measured directory count and bound the eight-byte rows at 1040. Each row's token agrees with the first word in its target block. The tokens are nondecreasing.

In **49 files per region** strict ordering fails. Each region has **100 excess token occurrences** beyond the number of distinct tokens counted within each file. A dictionary keyed by token alone can drop a valid block. Preserve order and use the row ordinal as part of the identity. Reject an ambiguous single-token edit unless it explicitly identifies the intended row. BF046–BF048 in the [animation study](../resources/animation.md) cover a more restricted edit path.

The XFS sound attribute files use a definition section. BF049–BF051 describe the reviewed property structure. The synthetic stream without a file service returns zero. That cannot validate interpretation of live sound attributes.

## The data source

MADP uses suffix `.mca`. For version 5 the words at 44 and 32 add to the file length. The relationship between words 20, 24 and 12 holds with an extra unit allowed at the upper bound. One file per region fails without that allowance. Do not assign a time unit from that inequality.

The synthetic memory-stream case supplies no playable data. It uses a 128-byte fixture and checks the stored length, the first halfword at 8 and the words at 12, 16 and 24 against the instance. It deliberately avoids a file-backed class identity. It does not open a real sound device, establish loop policy or verify an audible event.

## Auxiliary tables

The category filter and reverb tables have 12-byte prefixes. Their observed versions are 1 and 2. Counted rows occupy 28 and 44 bytes respectively. The direction set SDST has an eight-byte directory leading to variable groups. SCST follows its first eight-byte directory with a second list of offsets. Each of the latter two types occurs once in Japan and five times in each Western build. Preserve unknown fields. Check the [equipment studies](../appearance/README.md) for cases where selecting the correct model still left a separate voice or bank dependency.

Follow the [SCST reader and both selectors](../cue_events/curves.md) to evaluate an individual distance response. Two direction halves in the shipped set have repeated terminal keys. Preserve those coordinates when decoding the records.
