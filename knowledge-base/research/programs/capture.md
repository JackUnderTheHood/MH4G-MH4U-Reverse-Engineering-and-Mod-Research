# Where the old monster script recording stops

The previous [script study](../monsters/scripts-actions.md) stopped inside an opcode. The new work identifies a matching stock member. Keep the saved page and the complete stock resource as two separate observations.

## Compare the four preserved samples

| Check | Result in the Japanese data |
| --- | --- |
| Program owner page | The last 2,800 bytes agree with the beginning of a decompressed member. |
| Command page | All 4,096 bytes match the same content at member +0x2AF0. |
| Directory fragment | After accounting for the different bases, 22 program-zero starts and their null sentinel agree. |
| Opcode metadata | The 160-byte sample agrees with the stock program at the historical metadata location. The decoder uses 146 entries. |

The file match narrows the content to command key 40. Archives 40, 41 and 115 contain it and all three nonzero selectors request it. Some shorter stretches also occur elsewhere. A brief matching subsequence, a name or a single pointer would be insufficient. Neither the matching content nor the other preserved samples identify a unique active monster.

## Compare program 1 entry 0x1B

| Measurement | Saved page | Matching stock member |
| --- | ---: | ---: |
| Bytes available in this entry | 1,120 | 2,064 |
| Complete regular commands | 410 | 756 |
| Complete ends | 0 | 1 |
| Known full commands in the saved prefix | 410 | 410 |

The page ends with opcode 0x02 but has no room for its operands. There are 944 more bytes within the corresponding file entry. The [historical counts](../../data-tables/ai/script-commands.tsv) include 27 terminators among 1,221 complete records across the 28 visible starts. That convention explains the apparent difference of one when checking an intact entry. The file contains 74 entries in program 1. Its full directory, length fields, command walks and aligned endpoints agree.

Use the [reader](../../tools/enemy_scripts.py) to reproduce the stock side, including the same truncated extent and the comparison against the 28 summaries. Repeating the byte comparisons requires the four private samples listed by TB-eb33c3d0cf51. No missing bytes have been appended to a recording. A same-instance capture would still be needed to establish the original memory beyond the page and which commands actually executed.

[Resource selection](binding.md) · [Command format](commands.md) · [EPF042 through EPF045](findings.tsv)
