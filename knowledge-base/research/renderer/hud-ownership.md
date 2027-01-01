# Native text preparation and render ownership

## Text objects and caller responsibility

The first independent experiment intentionally used a constant three-character UTF-16LE input with logical length 3 and capacity 4 code units. This reduced value conversion and combat attribution to separate problems. The original pinned machine-code replay of the text setup proved forwarding and selected descriptor-pair writes on synthetic memory. The smallest supported native path through the text system was the following. [TS001, TS002]

| Function or block | Role and input | Established effect |
| --- | --- | --- |
| `0x00ACDF98` | Attach using owner and request identity | Establishes a descriptor pair from `0x00ACE9D0` |
| `0x00ACE9D0` | Owner pools and pair output locations | Constructs type-2 and type-1 objects using context fields `+0x00`, `+0x0C`, `+0x10` |
| `0x00ACF410` | Attached pair and owner state | Updates owner state and dirty fields |
| `0x00AC9B44` | Pair, UTF-16 input, count, transform-like input, stack context | Forwards into `0x00ACDD50` |
| `0x00ACDD50` | Descriptor and text context | Shared update path, including empty/reset handling |
| `0x00ACC2F8` | Child list and required count | Growth/shrink of child records, conditional link changes |
| `0x00ACC604` | Character workspace | Seeds [layout inputs](../typeset/inputs.md). Its helper sets slot `+0x64`. The [capacity counters](../typeset/children.md) are in the node state. |
| `0x00ACCE94` | Encoded text and context | Per-character lookup and record preparation via `0x00ADCC30` and `0x00CBC594` |
| `0x00ACE240` | Owner and mode | Inserts/unlinks active registration, updates flags |
| `0x00AED590` | Internal active-owner block | Channel and active-list checks before cache/tree processing |
| `0x00ACFB84` | Active descriptor tree/cache | Traverses owner state and calls draw-preparation routes |
| `0x00ACE504` | Paired descriptor and sibling chain | Dispatches record kinds |
| `0x00ACEDE4` | Companion/child records | Traverses children and reaches `0x00ACFEF8` family |

The managed owner creation entry at `0x00AECBB8` can replace an existing identity. Native IDs `0x400..0x463` belong to managed slots. Descriptor release `0x00ACF02C` returns a pool resource conditionally, and whole-owner teardown `0x00AED2C0` can remove the full registration by ID. The functions express different lifecycles. Copying the six context reference slots and derived H-relative `+0x18/+0x1C/+0x20` pointers reproduces addresses while leaving the retain obligations with the original objects. The renderer remains responsible for any later uses of those addresses. [TS001]

## Resource and binding preparation, EV234–EV268

EV234–237 identified the holder-table/resource selection and renderer-member relationship, with an incomplete E01 stop followed by bounded caller checks. EV238–240 followed 13 dependency values into ordered command fields and distinguished defaults from overrides. EV241–243 observed a raw record scheme with 64-byte stride and declared capacity 7,200 records, including a cleanup path that can leave an alias and an in-place writer without a local retain, lock or bounds check. EV244–247 reproduced selected native output and private record generation with offline ARM execution. The missed lower-call observation in EV249 established no upper-path rejection or draw failure. [TS002]

The next binding work addressed two separate resource lifecycles. The shader-wrapper resource at `+0x14` is obtained through a constructor fragment near `0x00BE2BA0`. The resource manager virtual `+0x38` maps to the internal target `0x00BFB74C`; virtual `+0x48` maps to `0x00BFBED8`. The ready branch uses the manager `+0x04` synchronization helper and increments resource `+0x48` while locked. A separate bit `0x80` refuses a resource. A full acquire may block or load, which makes an internal ready-hit range insufficient as a standalone capture API. EV253 modeled a restricted one-shot hold with an existing `+0x2040` then `+0x04` lock order and committed its record after checks. EV254 composed this with font/texture capture, retaining the already acquired shader if later font acquisition failed. EV255 exercised one complete capture-to-stop fixture, with visit 1 opening, visits 2–180 making 179 submissions, visit 181 stopping, and ten later visits silent. Eight allocation faults, publication failure and cache-service failure were exercised against simulated peripheral services. These numbers describe CPU control and production in that fixture. [TS003]

The four Group bindings 391–394 share a single physical private 64-byte region. Its four Q pointer slots are `+0x1C`, `+0x20`, `+0x24`, and `+0x28`; the following private publication word is separate. A four-record reservation would misrepresent that allocation and its aliases. EV267 replaced cross-visit Common and Layer borrows with private 160- and 48-byte copies. The first copy still needs valid source data that the current producer has finished initializing. A conflict in either binding restore retains the uncertain state and returns 2 without overwriting the conflicting slot. EV268 moved the unit 3 parent-resource `+0xD0` first read into the existing capture-protection interval. [TS005, TS007]

## Native renderer, registries and lifecycle

The names below identify local roots in the bounded static chain. Native manager publication and destruction are linked to concrete object fields. [TS004, TS005]

| Root | Relationship |
| --- | --- |
| M | Outer manager, globally published at `0x01037C38` |
| Vn | Embedded producer context `M+0xA0`, passed by `0x00BDBA80` to `0x005CB668` |
| W | Default descriptor manager, globally published at `0x01037C3C` |
| G | Inline entries at `W+0x2C`, eight bytes each |
| V | Actual renderer argument of the private producer |
| L | Embedded consumption context `M+0x6F10` when M identity is established |
| H | Private HUD page, containing capture, owner, scratch and binding state |

`0x005CDA7C` publishes `Vn+0x10=G`, `Vn+0x08=[W+0x18]`, `Vn+0x04=[W+0x24]`, and `Vn+0x0C=[W+0x1C]`. The following initialization copies the first word of each G entry to Vn's table beginning `+0x210`. A copy of such a word carries neither the registry nor the resource reference count. Static propagation establishes the candidate source of V, while the original upper-camera virtual calls through the receiver at `0x01037C1C` and then `0x01037C64` leave the run-specific current V-to-Vn identity conditional. [TS005]

W is published by `0x00BE2B5C` before table initialization. `0x00BE25BC` clears [8,192 bytes](../registry/manager.md) of inline G and draws descriptor array/count from its source resource `+0x68/+0x6C`. Low six bits of descriptor `+0x08` select construction policy. A kind-4 or kind-11 route requests `0x68` bytes aligned to `0x10` and invokes `0x00616E40` when allocated. Publication can contain a null first word. The auxiliary G word depends on descriptor kind, which rules out a universal auxiliary reference-count interpretation. [TS005]

The constructor initializes an object reference count at `+0x08` through `0x00622D90` and writes numeric/flag fields at `+0x58..+0x67`. `0x00622C28` forwards the count location to the increment primitive. `0x00622D14` updates that same count on release, then may dispatch virtual destruction or `0x00BDF47C` on last reference. In W teardown at `0x00BE2C68`, kind-4 entries release first, later fields clear, backing resources are freed, and the global clears after cleanup. A late global-null check is too late to rule out ongoing teardown. Both the alternate factory `0x00CEEED4` and the dirty support-index update path `0x00BE2B24 -> 0x00BE2820` remained possible contexts for source changes. EV299 and EV346 had bounded no-hit observations. Neither established global absence or a shared reader/disposal lock. [TS005, TS029, TS030]

The retained-binding alternative used the ordinary `0x00622534` receiver path whose nonnull replacement is incremented before publication at `0x006225EC`. Native ownership of a retained receiver is distinct from private ownership. A late acquisition must establish validity before the increment, including exclusion of the initial lookup/cleanup race. Aliased per-slot acquisitions still entail two distinct reference obligations. EV346 and EV347 did not produce a relevant matching hold sample during the tested village intervals. This motivated construction of private encoded B values using the already identified constructor. [TS029, TS030, TS031, TS032]

## Order, lifetime and stopping conditions

Common and Layer are generated by `0x00ADCCE4` and `0x00ACF458`. Both publish their reservation pointer before completing content stores, respectively at V `+0x824` and `+0x83C`. The bounded local Layer stores cover the first 36 bytes of the 48-byte reservation. The local window also does not account for the entire Common tail. Data-copying responsibility depends on the selected reader, plus source validity through the first copy. A private copy protects that copy against later arena overwrites. The original source, object references, backing allocations, and pending native command records each have their own last-use boundary. [TS005, TS007]

The EV276–279 composed startup/callback fixture used a cold capture visit, a separately published render session and a finite producer interval. It exercised controlled nesting, closure during busy state and restoration conflicts. Quarantining a partially retained reference, stopping additional calls, unregistering an owner, releasing a reference, and freeing backing are distinct operations. Even a closed route can inspect its resolver/page/gate state. A previously registered packet can retain copied dependency pointers after producer slots have been restored. The accepted policy retained private and acquired resources rather than speculatively destroying them on the last numbered visit. [TS005, TS008]

The [producer study](producer-consumer.md) follows the adjacent command and entry stores into native list publication. This is the point at which object ownership must survive beyond an otherwise successful CPU call.
