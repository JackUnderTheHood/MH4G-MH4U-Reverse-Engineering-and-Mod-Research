# Which departure check can win?

Start from the monster owner. Follow `+0xE28` for common state and `+0x8D88` for family work. The family byte and the common scene byte are separate inputs. `DMF001` and `DMF002` are order tests. They replace the decision services with chosen return values, record the arguments, and compare the complete sequence, including calls that must be absent. Consult [the departure gates](../ecology/README.md) for the individual services.

## Rath

A family byte of one at `+0x80` blocks scene 18 in area five. Other routes use the table below. The pending request check comes first, then the destination check. At the HP check, two succeeds immediately. One suppresses the area scan. For raw selectors one through four an intervening actor search can still decide the result when the quest word differs from `0x335` and the percentage test returns zero. For this search, one terminates with false and two with true.

| Scene | HP argument | Area argument |
|---|---:|---:|
| 1 | 5 | 8 |
| 2 | 7 | 4 |
| 3 | 8 | 5 |
| 5 | 8 | 6 |
| 13 | Row byte 1 | Row byte 0 |
| 15 | 9 | 8 |
| 17 or 18 | 5 | 4 |

The scan gets the original R1 in R2. Raw selectors five and six share one table. For other selectors, scene 13 passes null in R3. Scenes 3, 5, 17 and 18 each select their own table. The remainder split into raw one or three versus the rest. A second pointer travels on the stack. The same-area roster check and then the residence check can still succeed when scanning did not.

## Najarala

Raw `0x17` admits scene 3 with arguments 8 and 5. Other raw values admit scene 4 with arguments 6 and 7. Both admit scene 13. After the pending request check, a nonzero percentage predicate suppresses the area scan. A nonzero byte at the start of family work suppresses the HP and final residence checks. An HP result of one skips to the roster check. For the area scan the stack pointer argument is six bytes past the R3 table.

## Regional check

The Rath exception compares a full quest word at `+0xAD4C` in Japan and `+0xAD50` in both overseas builds. See [the separate terrain consumer](../quests/terrain-policy.md). A scene value of 13 in the monster state is insufficient to prove a valid row. The low session byte at `+0xC8C` must also equal 13. Quest flags at `+0xAD60` or `+0xAD64` must overlap `0x40010000`. The address is the quest base plus `0xD9A4` in Japan or `0xE1AC` overseas, plus seven times the unsigned key modulo ten. An unavailable row yields zero from either byte reader. An actual second byte of 255 suppresses the HP call.

## Facing

`DMF006` and `DMF007` isolate geometry from target selection. Subtract the owner position from the first cached target on X and Z. The test intercepts the direction service after checking S0 and S1. The resulting facing plus bias wraps to a halfword. Scale and truncate the unsigned step, take the low half, then move along the shorter modular distance. A difference of exactly `0x8000` takes the subtract route. The caller stores a whole word and returns equality. No travel, human-selected target, angular unit or finished departure follows from this test.
