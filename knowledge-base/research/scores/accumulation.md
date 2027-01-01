# One received amount, several different scores

A damage event supplies an amount to J12-16091. It can change a target score, a threshold word and a timer. To determine actual HP loss, follow the separate [HP path](../monsters/combat-hp.md).

## What the event changes

Use R0 for the victim, R1 for the mode, R2 for the index and R3 for the incoming signed amount. In these controlled cases the first stack word is zero. Call the scaled amount **d**. The table gives the ordinary test before any additional actor-specific effects.

| Mode | Expression capped above at 2000 | Destination on the tested path |
| --- | --- | --- |
| 0 | 50 + 20 × d | One hunter word from S+0x298 |
| 1 | 50 + 15 × d | One peer word from S+0x2B0 |
| 2 | 50 + 12 × d | One secondary word from S+0x2A8 |
| 3 | 50 + 10 × d | Each admitted hunter in the test roster |

The individual writers J12-15967, J12-15965 and J12-15966 add these signed changes and clamp their words to 0 through 40000 for the bounded inputs. A positive secondary change can be halved. On a different mode-zero branch, hunter-specific predicates can also scale the amount. J12-15969 reads a hunter score.

For example, with ordinary scaling and d equal to 13, mode zero adds 310 to the score. It also adds 20000 to the hunter's [threshold word](distance.md) through J12-16059 and calls the mask and timer writer. With d equal to zero the score change is still 50 in this test and the clock is activated. The extra threshold addition is skipped. This makes the two arrays easy to distinguish without an emulator.

## Scaling before the event

J12-16038 returns nonpositive inputs unchanged. With the other predicates clear a positive amount uses the float at S+0x400. The conversion truncates, then takes the signed low halfword and keeps at least one. A large synthetic input distinguishes signed narrowing from a simple large-number cap.

On the controlled special path, a previously absent bit in S+0x500 can enable factors 3 or 2 for the two tested input modes. Values 67 and 68 at +0x4B0 bypass those factors in the cases. The bit is recorded. A repeat with the bit present and a negative response from the separate predicate uses ordinary scaling. This is a conditional branch, not a universal damage multiplier.

## Periodic contributions

J12-16521 reads the table at tune root +0x24. It can use a separate profile for each target class. J12-16219 obtains cutoffs and signed rates, falling back for missing pointers. On the mode-one path it checks range, action conditions, descriptor history and candidate-specific conditions. Other modes can use the fifth word directly. The following defaults were checked using the stock records in each program. Column values are in local units.

| Class | Four inclusive upper limits | Five rates in increasing band order | Rejected rate |
| --- | --- | --- | ---: |
| Hunter | 1000, 2000, 3000, 5000 | 3, 2, 2, 1, 0 | −15 |
| Secondary | 1100, 1800, 3000, 5000 | 2, 1, 0, 0, 0 | −15 |
| Peer | 500, 1500, 3000, 5000 | 2, 1, −1, −2, −2 | −15 |

For a hunter index below four, one branch uses the cached primary distance. In the counterexample the body's live position is far away and the cached value is close. The rate follows the cache. The other tested types measure from the candidate's position. An available condition bit 0x1000 adds the sixth word. The prior-target test with group 7 exercises an eighth adjustment. This part has additional modifiers. A valid peer gains the calculated amount, but an occupied peer in a disallowed action can instead have its score cleared.

See SCF024 through SCF037. Use [the weight cases](../../tools/scoring_probes.py) to reproduce the specific inputs. State, eligibility and equipment predicates need separate verification before predicting behavior in a quest.
