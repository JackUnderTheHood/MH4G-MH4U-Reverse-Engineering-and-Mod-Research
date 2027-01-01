# Companion additions and fallback properties

The direct builder can hand the event to `J12-16749`. A seed divisible by three enables an ordered scan. The first matching code wins regardless of the order in memory.

| Code | Event mask | Base magnitude |
| ---: | --- | ---: |
| 32 | `0x04` | 25 |
| 33 | `0x02` | 28 |
| 34 | `0x01` | 25 |
| 31 | `0x20000` | 13 |

Work `+0x368` bit 21 enables a factor of 1.10. With bit 27 as well the factor is 1.15. Bit 27 alone leaves the value unchanged. These magnitudes use the positive integer part of the result. The probe starts with an unrelated bit and a separate nonzero upper word to catch destructive replacements.

If no code wins, the property service chooses the mask. Tested answers 1 through 5 select `0x10`, `0x20`, `0x40`, `0x80` and `0x200`. Answers 0 and 6 give zero magnitude. For a supported property `J12-16778` uses numeric service nine. Code 94 adds ten only to a positive base. Option bit 13 then enables a factor of 1.08, or 1.10 with bit 28. Test this independently of the ordered scan.

The event mask at `+0x40` merges by OR. The halfword at `+0x48` is replaced. Compare the earlier contribution path in [Life](../life/damage.md) before interpreting this magnitude. This experiment controls the item service and makes no claim about the frequency or final damage of a given item.
