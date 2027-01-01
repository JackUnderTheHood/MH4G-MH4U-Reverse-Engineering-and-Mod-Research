# Native damage arithmetic and actual HP loss

## Resolver and arithmetic

In MH4G JPN v1.2, the [roster pass](../contacts/roster.md) at `0x00BDA990` selects an event and target. The [pair test](../contacts/geometry.md) at `0x00BD42B4` checks their shapes. A call at `0x00BD49DC` reaches the monster contact resolver `0x00BCFBEC` and returns through `0x00BD49E0`. The resolver retains the affected object in `r7` and the hit record in its local frame. Calls into `0x00919598` pass the victim in `r0`, mode in `r1`, selector in `r2`, and a signed amount in `r3`. `0x00919598` is a mode-dependent accumulator and calls a scaling routine. Its inputs include events that cannot be mapped universally to individual HP changes. [DS001, DS002, DS003, DS008, DS009]

For the ordinary positive player-contact path, the late November static study and ARM replay establish the following inputs. They apply to the examined retail resolver and exclude special-case override branches. [DS008]

| Native site | Role |
| --- | --- |
| `0x00B55DDC`, `0x00B58E30` | Select 40-byte attack row; copy physical power from row `+0x04` into hit record `+0x38` |
| `0x00BCFC14`, `0x00BCFC68` | Signed power enters the physical channel in `s17` |
| `0x00BD0248`, `0x00BD0270` | Applicable melee physical and elemental sharpness factors; separate seven-entry tables at `0x00F97C60` and `0x00F97C7C` |
| `0x00B58BA8`, `0x00B58BAC` | Signed affinity and event roll seed inputs |
| `0x00BD121C` through `0x00BD1308` | Compare seed modulo 100 with signed affinity; ordinary physical multiplier 1.25 or 0.75 |
| `0x00BD1314` through `0x00BD138C` | Additional attacker and subtype gates for elemental critical effects |
| `0x00BCFE30`; `0x00BD411C`, `0x00BD085C` | Select hitzone row; use appropriate cut/impact channel or shot column 2 |
| `0x00BD0F54` through `0x00BD10BC` | Select elemental channels using event flags and their individual hitzone bytes |
| `0x00BD111C` through `0x00BD1130` | Accumulate elemental result in `s18` before additional conditional factors |

The physical result is the product of six floating-point inputs, represented by `s17`, `s26`, `s16`, `s20`, `s19` and `s25` at `0x00BD1630`. The resolver adds `s18` at `0x00BD1650`. Values greater than zero and below one receive the native minimum of one; conversion truncates toward zero and the resulting signed halfword is staged in a stack word. `0x00BD1DF0` forwards it to the `0x0090B7A0` call at `0x00BD1E00`.

`0x0090B7A0` calls the factor helper `0x009157C4`, which reads target state `+0x400` at `0x009157EC`. In the ordinary path `0x00915898` applies the received-damage factor, truncates toward zero and reapplies the positive minimum. The returned integer becomes `r4` at `0x0090B7D0`. The special mode-2 positive override at `0x0090B7DC` can produce 10000. The P7 source refuses the override in its peer admission. [DS008, DS010, DS013]

The target factor is distinct from HP and attack scaling. Native roster setup at `0x00673FCC` and `0x00810E54` initializes the three adjacent selectors at state `+0x414`, `+0x415` and `+0x416`. At `0x0090C5A0`, the received-damage selector chooses a 32-byte parameter row with the factor at `+0x08`, written to state `+0x400`. Additional adjustments include the branch at `0x0090C620` and the helper's conditional paths. This establishes field flow without a universal table of quest values. [DS008]

### Arithmetic controls

| Modeled physical + elemental | Target factor | Merged integer | Contribution |
| --- | ---: | ---: | ---: |
| 10.8 + 5.5 | 0.70 | 16 | 11 |
| 10.8 + 0 | 0.70 | 10 | 7 |
| 10.8 × 1.25 + 5.5 | 0.70 | 19 | 13 |
| 0 + 5.5 | 0.70 | 5 | 3 |
| 0.2 + 0 | 0.50 | 1 | 1 |

The independent selector replay held the merged input at 16 and produced 11 with a selected factor 0.70 and 14 with a selected factor 0.90. These are seeded ARM executions with false target override checks. The ordinary native integer `r4` is the P7 displayed quantity. They cannot establish HP loss on an actual monster, the frequency of special branches, or the parameters used by every quest. [DS008, DS010]

## The eight-slot ledger and revisions of the pairing model

The improved observation site became `0x0090B7E4`, inside `0x0090B7A0`. The entry register contract immediately before the native halfword addition is adjusted signed contribution `r4`, victim `r8`, state ledger base `r5 = state + 0x4B0`, slot `r6` and hit/source record saved at `[sp]`; the native store occurs at `0x0090B7EC`, with the next instruction at `0x0090B7F0`. The store is to `state+0x4B4+2*slot`, where the bounded ordinary slot is 0–7. The return word `[sp+0x14]` identifies the `0x00BD1E00` caller (`0x00BD1E04`). These are interior sites of a native function. Slot identity is a ledger index; anatomical part and bone correspondence remain unqualified. [DS004, DS005, DS009, DS010]

The research went through three correlation policies. Stage 1 proposed FIFO pairing between the accumulator and HP helper. Stage 2 disproved that cardinality by finding a sum of eight signed halfword slots before a reconstruction commit; it proposed per-victim epochs and mixed-source handling. Stage 3 found the reconstruction routes `0x0093641C` → `0x0093691C` → `0x008F8138` → `0x00909930` → `0x00925128` and a separate clearing function `0x00926EE4`. The latter had two indexed direct callers in the examined static image (broad state initialization and a 32-slot manager reset loop). The earlier short-lived FIFO/epoch proposal was withdrawn in favor of contribution capture independent of the later sum. Subsequent native gameplay evidence did encounter repeated ledger clearing in an ordinary-hit session. Therefore the reconstruction evidence remains valid but the assertion of exclusively persistent totals for all paths is too broad. Before/after snapshots can miss a temporary increment completely. [DS003–DS005, DS009]

### Historical positive captures

| Sample | Result and boundary |
| --- | --- |
| Player LV2 normal shot | Native discriminator 1, contribution 48, selected slot changed 0→48 |
| Large monster contact on a small monster | Discriminator 2 and contribution 1 on a distinct victim; different broad source class |
| LV2 piercing rapid fire | Five accepted contributions 13, 12, 13, 16, 13, total 67, in victim order A/B/A/B/A. Retain separate equal-value events and target identity. |
| EV541 overkill | Contribution 62, slot 0→62, raw HP 18→−44, helper-final HP 0, measured helper loss 18. Operator clarified two trigger pulls, first miss and second on a small monster. |
| Nov 17 single sword slash | One Charge Blade sword slash on Tigrex, HP 2900→2882. After the ledger store slot 0 was 18 while HP remained 2900. Final snapshot had eight zero slots. Watch notifications later reached 2882, including return into the outer function at `0x0090A27C`. The exact outer return token and the saved source byte were missing. |

The first three result rows are the Stage 3 historical samples. EV541 recorded two complete same-invocation entry/post pairs and one matching source ring record. The Nov 17 data were gathered with JIT on and a watchpoint stop delayed to `0x0091D5FC`, consistent with the post-store path. The 108 stops, including 105 on the first ledger word, caused severe observed stutter. An earlier Nov 17 run timed out before the attack cue. The later observer corrected ACK handling, and default operation was changed to two stopped snapshots without data observers during play. That default still lacked a live qualification for capturing the transient increment. [DS005, DS007, DS009]

## HP writer and finality

`0x00925128` is a native HP-changing helper with identified fields. At raw store `0x00925148`, `r0` is the affected object, `r4` points to state, `r3` is its previous HP and `r1` is the new raw value. State HP is signed and stored at `+0x3E8`; the helper also performs clamp/conversion processing and has a later store at `0x00925194`. At `0x00925198` the helper's final HP can be read, but old HP must be preserved from the first stop because `r3` no longer contains it. The outer caller may continue with further setters or reactions. [DS003, DS007, DS009]

For a living target, the nonnegative difference between old HP and the helper's clamped value measures a helper invocation. EV541 gives the clearest counterexample to equating this with the contribution. The helper had 18 HP to remove, although the contribution was 62. The P7 contribution display follows native damage production independently of death clamping. The reported HP delta must carry its own observation boundary. [DS007, DS008, DS013]

The detached EV534 correlator required identity and completed causal linkage before emitting HP-loss events. The later one-shot diagnostic plan refined this into an exclusive ordinary survivable hit, exact resolver frame, ordered HP stores, native return and final identity readback. A contribution producer SP `P` corresponds to resolver SP `P+0x18`; `[P+0x114]` holds `0x00BD49E0` and the resolved return restores SP to `P+0x118`. The verified resolver epilogue site is `0x00BD2EC4`. A second caller return restores another `0x188` bytes. These are static and prepared observation rules. Both attempts in the saved report fell short of the complete event admission. The full outer-final relation, resets during other attack types, same-hit splitting for simultaneous sources, and generation identity over map transitions remain open. [DS009, DS032]

An earlier Najarala and Rathian test accepted seven raw HP writes at `0x00925148`. It compared the previous value with the raw result floored at zero. The reductions calculated this way totaled 18 for Najarala and 9 for Rathian. The last accepted write went from 2,357 to a raw 2,355. The test used the transient peer reference at actor `+0x1AC8` for this pair. An earlier capture had an unreliable old value. The recorder did not measure HP at helper return or after subsequent writers. See [the AI study](../monsters/combat-hp.md) for the acceptance rule. [DS006, IF124]
