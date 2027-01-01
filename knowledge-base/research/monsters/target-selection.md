# Candidate quantities, target descriptors and caller provenance

## Separate layers of native target processing

Candidate arithmetic, descriptor authoring, typed resolution, cached geometry, accepted actions and actual contact are separate observations. Candidate selection at 0x00909154 reads four primary and two secondary quantities. They occupy S+0x330 and +0x340 with four-byte entries. Their corresponding masks at +0x290 and +0x292 contain four and two eligibility bits. Per-index timers start at +0x354 and +0x364. The quantities are compared to 0x4E20 in the bounded path, with raw units. The primary mask/timer author routes through 0x0091DBD0 or a qualified 0x008FE96C branch; timer expiry 0x0092BDF0 clears corresponding masks. Selection and threshold reset reach 0x00909154 and 0x00904718. Of 453 literal writer candidates in 199 indexed functions, the review confirmed 25 S-based writers, rejected seven as different-object collisions and retained 421 as unresolved.

S+0x3D8 is a timer-control bitfield and +0x3DC a value passed into the bounded timer path. Their author remained unresolved among the reviewed candidates. S+0x3E0 is an observed result byte with an FF sentinel. Candidate selection calls 0x0092A6BC on primary paths and 0x0092A548 on secondary paths. Qualified stores in those helpers establish branch-dependent state changes. A full +0x3E0-to-descriptor edge is open. No universal numerical hostility total or complete sensory input model was recovered, and actor ownership of all six candidate entries is unknown. (IS004, IS005, IS009, IS010)

See [the three-region threshold replay](../selection/thresholds.md) for the narrower mask stores, signed comparison, timer subtraction and fallback order. The open writer counts above describe the original literal-offset survey.

## Descriptor columns and typed registries

| State-relative base | Bounded role |
| --- | --- |
| +0x278 | Per-selector type byte |
| +0x27A, +0x27C, +0x27E | Adjacent selector-indexed byte columns with partial interpretation |
| +0x280 | Per-selector raw word/index column |
| +0x288 | Per-selector normalized halfword column |
| +0x218 | Cached geometry per selector; space and fourth component unknown |
| +0x198 | Owner position vector used by turning |
| +0x1AC | Turn/orientation result; native units unknown |

Author 0x009003F4 reads input selector from its incoming stack and derives column addresses. Normalization at 0x00918590 and typed resolution at 0x009241AC operate on this state. Resolver 0x009168C8 also reaches the typed dispatcher. Type3 calls roster lookup 0x00679168 at 0x009244E0 and tested indices resolve the current manager object. Type1 and Type2 use distinct registries. A raw index requires its type and current identity before dereference. (IS003, IS005, IS009)

The October pointer review follows two direct callers of candidate body 0x00907DC0 (entry distinct from a recorded interior alias). In the descriptor path, 0x009003F4 supplies four selector-indexed column addresses through outgoing stack slots. The 0x00918590 normalizer has a 0x88-byte frame. Only switch cases 0–4 reach call 0x00918640, with r1/r2/r3 pointing to S+0x278/+0x27A/+0x27C plus selector. The 0xD8-byte body saves input r2 in r10 and has branch-dependent byte stores through all three pointers, including type-byte store 0x00908F30.

The second direct call at 0x00676FB4 supplies current SP+0x14, +0x28 and +0x2C. Its frame is 0x28 bytes, so the latter two point to entry SP and entry SP+4. The caller reads those three bytes after return. Exact pointer flow and stores are A-grade. Interpreting the reread bytes as values produced through those pointers is B for this caller. A common scratch object, stable actor ownership, a universal output ABI and an atomic full descriptor tuple remain U. (IS010, IS011)

## Correction at selected caller 0x00938DC4

The second indexed direct site 0x006BFD64 really does call 0x009003F4, superseding an earlier incorrect branch-target statement. Its selector provenance was not audited. At 0x00938DC4 the selected caller puts r10 into outgoing stack slot zero at 0x00938DC0. After saving 32 bytes and reserving 32 more, the target reads entry-SP zero at 0x00900404 into r4. Earlier in the caller, 0x00938D6C reads a pointer via r5 and 0x00938DA8 reads the +0x3E0 byte into r3. Comparison with FF can bypass the call. The byte remains in r3 at the call boundary while r10 travels in the stack channel. These are distinct confirmed channels.

The first report correctly left r5/r6 alias and r10 preservation unknown because five direct BL sites intervene after initialization. The later body audit narrows the paths.

| Prior site | Target | Bounded path and preservation |
| --- | --- | --- |
| 0x00938BC4 | 0x0064AE40 | First in pair; leaf preserves r5/r6/r10 |
| 0x00938BD8 | 0x0064CEE8 | Second in pair; preserves r5/r6/r10 across both exits |
| 0x00938C10 | 0x002ADF20 | After loop or local bypass; preserves r5/r6/r10 |
| 0x00938C38 | 0x0092F558 | High-counter route; explicit r5/r6 save/restore, nested r10 effects unknown |
| 0x00938C48 | 0x0091F0D8 | Same high-counter route; normal return restores r5/r6, tail and nested effects unknown |

The first two sites can execute in a 12-iteration loop. A conditional branch at 0x00938B90 goes directly to 0x00938C58, bypassing all five audited calls. On the call-free continuation through 0x00938D6C, the state gates and non-FF check admit entry with r10=0 and r5=r6+0xE28. The earlier state read and target-side S alias on this conditional path. This establishes selector stack value zero there, independent of the loaded byte.

The high-counter path through the last two calls branches to 0x0093DE0C and exits without reaching the selected call. A different indirect route through 0x00938F7C has possible re-entry unknown. Final register values after the separate tail target of 0x0091F0D8 and nested-call preservation of r10 remain unknown. The callee's use of incoming r3, full meaning of +0x3E0, sustained opponent ownership and runtime effects remain unresolved. (IS012, IS013)

## Subsequent three-region tests

The [distance updates](../scores/distance.md) locate additional indexed writers. The [actor scores](../scores/accumulation.md) occupy another array. See [the maximum and distance searches](../scores/choice.md) for ties and floors. A [same-actor program 3 replay](../scores/descriptors.md) confirms one path from the crossing lane through R3 to the selected descriptor and the corresponding hunter vector. The broader ownership question remains open.

## Behavioral limits

The historical Gravios test showed successful peer-directed action under persistent Type3 intervention. The later Rathalos test showed exact peer-vector equality across new attacks that remained hunter-directed. Najarala tests showed both a rejected geometry-only intervention and a later native-author substitution that briefly worked before competing authors prevailed. See [large-monster interaction experiments](aggro-experiments.md). A durable target transfer needs coherent descriptor generation and downstream action ownership evidence. Damage needs independently attributed contact and HP change. (IS014, IS015, IS020, IS024, IS026, IS028)
