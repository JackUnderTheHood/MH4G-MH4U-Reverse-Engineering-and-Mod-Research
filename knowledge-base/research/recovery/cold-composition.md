# Native timing, selected construction and cold CPU composition

## Clock progression and eligible traversal

The normal observed static order places the accepted native base-clock call at `0x0062D8C0` before the post-call continuation `0x00ADE268`. The same main invocation later reaches renderer start and draw, through the manager route and eventually the generic HUD producer. EV546 used this as a possible source phase for an animation update; it did not establish a unique update or displayed-frame cadence. [CS001]

EV576 revisited the producer ordering rather than treating any generic HUD callback as a submission bracket. The owner loop calls `0x00ACFB84` conditionally. An empty list can reach `0x00AED60C` without a generation call; other paths dispatch cached records. Within native `0x00ACE82C`, a zero pending count in scratch+0x20 skips the submission phase. Its selected nonzero path brackets optional output creation with `0x005CE31C` and `0x005CE2FC`. The generic HUD return point falls outside that bracket. Primary review also corrected a false manually transcribed prologue for the first helper: the selected window saves only r4 and LR at its entry. [CS007]

EV582 reviewed the clock-scope component against the selected raw instruction windows. Its four modeled entry/return envelopes saved the full relevant general registers, user condition flags, FPSCR and D0–D15 in 192 bytes. Thirty synthetic cases checked caller-clobber adversaries, preserved scratch tails, and alignment. Its context plus recorder storage accounted for 4,364 bytes before placement or other backing, and measured hook-relative stack peak was 464 bytes. A fixture restoration result provided no causal live link. [CS008]

An earlier EV674 pause captured the two single-precision fields F+0x2C and F+0x5C as 60.0 and approximately 1.0000513 respectively. Those repeated passive byte reads established the sampled field state without establishing the post-base caller phase. [CS077]

In EV681 seven ordered natural stops connected a post-base parent, renderer entry, one selected HUD visit and draw exit in one thread and stack chain. The HUD frame lay 320 bytes below the parent's stack, and the four saved links pointed through the expected HUD, camera, dispatch and main-return sequence. F+0x290 referred to the current manager, while the HUD renderer was at the manager's embedded +0xA0. Current clock fields F+0x2C and F+0x5C were 60 and 1 respectively, giving the previously defined processed 1/60 sample. These are observed field values and a sampled association. A single sequence could not demonstrate unique update identity, all callbacks in the frame, pause/speed policy, input ownership or actual screen cadence.

EV704 next localized one selected target node's direct generation callsite at `0x00ACFDD4`. The bounded name/table membership and saved frame joined to that target, and the alternative cached generation site did not win the stop. The branch to the native generator had not executed at that final stop. It established eligibility for this sampled route while leaving actual emitted entries and recurring generation unresolved. [CS012, CS013]

## A cold seed can fail behind a valid outer return

EV592/593 reproduced an early initialization gap with selected native allocator, size-query and seed instructions. A native reported size of 16,388 or 16,400 bytes passed the initializer's lower-bound test yet failed the seed's exact 16,384-byte requirement. Its descriptor retained the acquired pointer, phase2, attempt1 and fault0. The outer transaction's handoff had already stamped diagnostics before invoking the HUD initializer, then restored its own transaction result3 irrespective of the later HUD return0. An exact native size or a separately splittable 20-byte suffix passed the seed in the modeled cases; the two absorbed suffixes failed. Eleven scenarios (22 ordinary calls) showed why descriptor phase and shared transaction status alone were inadequate evidence of completed HUD initialization. A seed refusal held the existing object rather than repeating acquisition. [CS009]

## Typed allocation versus computed geometry

The EV731 four-digit capacity profile brought the 84-leaf constructor into the selected native callback and destructor/reference-release families. The final allocation/free endpoints were still doubled. Ordinary native typed construction and resolver paths executed, and the two different modeled receiver roles were kept distinct. The eight requests comprised:

| Object | Each request | Count |
| --- | ---: | ---: |
| Managed wrapper shell | 44 bytes, align16 | 2 |
| Managed payload | 6,720 bytes, align16 | 2 |
| Simple wrapper shell | 24 bytes, align16 | 2 |
| Simple payload | 1,344 bytes, align16 | 2 |
| Total requested | **16,264 bytes** | **8** |

The 12 offline cases covered normal completion, a null result at each of the eight acquisitions, wrong allocator family, and held allocation/cleanup. The successfully constructed wrappers had reference count1 and a fresh stamp of all ones. The new context did not publish partial roots before all eight requests returned. Success left allocation sentinel data in the payloads: generation had not yet run. The later selected prepare path was still needed to establish its bank pointer relationship. The numerical total excludes the actual returned capacities, framework/body allocation, renderer and other resources. [CS014]

EV743 added the existing native material chain and five-descriptor Groups input to the compact cold composition. The material source led through `0x00AD1710`, `0x005CC304` and the lookup leaf `0x00BE2B44`. The latter uses W+0x14 to access metadata, key+0x14 as a base index, and metadata+0x70 as a program-pointer table. The checked four-entry table / index3 / 84-byte shader prefix was an explicit model. Three normal cases returned1, one descriptor refusal returned0, and two deliberately stopped calls preserved partial references. The prefix was not a complete shader, texture or resource inventory. [CS015]

EV755 brought cold font capture, four-digit text preparation, body selection, material/Groups and a first native numeric consumer into one instance. Eight typed allocations still returned through model endpoints; bank source geometry and append identifiers were supplied fixture inputs. First and repeated consumption emitted 1,910 and 30 words from a 272-byte command and its eight-byte entry. Comparing all 1,940 words with the earlier reference found a sole address-derived word difference, independently explained by the converted bank-address arithmetic. A separate absent-scissor control remained held before its read, with no packet or consumer publication.

The integration exposed several type/phase mismatches. The cold text style 200/80 refused the selected Groups input contract, which accepted the retained 176/140 source style. Existing unit retention used a deliberately borrowed modeled cache with a caller-owned context. A font-child object had been incorrectly supplied as a material-wrapper entry: its attempted +0xD0 access was outside the modeled metadata. Construction then used the existing explicit fallback route with an empty material-table input. The capture renderer and private render target remained separate. These corrections moved model inputs to the right call contracts without changing the corresponding guards. [CS016]

EV761 generated the 6,720-byte bank and 21 templates in the same cold instance. The native profile here used 272 bytes for the first closure and 240 for each of the twenty later closures, totaling 5,072 bytes. Four distinct deliveries selected keys 0, 0, 1 and 20 at fixture ages 0, 0, 20,000 and 1,080,000 microseconds. At 1,100,000 microseconds the closed state refused a later append without non-stack writes; the retained pointers then produced output lengths 1,910/30/86/86 in the selected CPU consumer. The harness scheduled the consumer after reading the model frame array; it did not execute a complete game-native frame publication/fetch/retirement sequence. [CS017]

## Native receiver identity and finite input extent

EV831 corrected a base-vtable-only hypothesis about camera dispatch. Native base construction uses the static table 0x00E4B17C, and the derived construction overwrites that table with 0x00E4C524 on the same published object. Both +0x28 slots select `0x00AD7558`. The manager's renderer remains the embedded M+0xA0 object and the scene argument is the loaded value at M+0x6C28. Merely matching a function pointer was insufficient to identify the whole object. EV834 subsequently observed the derived table and its selected target, both source graph edges and the nine consumed target words, with a full reverse reread. That confirmed the sampled type/pointer facts, not native scheduling or mapped ownership. [CS018, CS019]

EV850 substituted the three directly captured zero W-table rows (439–441) for earlier dummy nonzero cells. The selected 19-slot preparation still visited those rows, with 16 nonzero values and 780 zero pairs across the modeled table. CI and QC resource inventory counts shifted to 48/64 and 90/96, but the resulting 6,720-byte bank, 5,072-byte commands and 8,448-byte CPU output were unchanged. These counts belonged to the fixture, not a complete live owner inventory. [CS020]

EV866 expanded the finite resource predicate from three root spans to twelve complete usable spans, adding eight selected shell rows and the raw backing of the kind10 object. The shell profile used rows 57, 156, 160, 209, 251, 396, 397 and 398. Shell families and minimum sizes differed:

| Kind | Rows | Minimum shell bytes |
| --- | --- | ---: |
| 10 | 57 | 60 |
| 4 | 156, 396, 397, 398 | 104 |
| 5 | 160 | 56 |
| 6 | 209 | 48 |
| 7 | 251 | 116 |

This was a synchronous extent/input contract with no acquisition, retain or free. The actual current receiver and complete holding still needed separate proof. [CS021]

EV890 strengthened the existing joined cold completion with 84 exact leaf assertions and 21 exact template assertions. Each returned leaf preserved the source glyph, filled its selected 80-byte record and matched the corresponding golden slice. The template check matched first/later cursor deltas (272/240), one entry advance, header 0x20000000 and four-vertex count/start. Changed glyph, missing final destination byte and changed geometry independently refused in artifact-derived counterexamples. Those were checks of the oracle, not additional native calls. The saved T-role annotation distinguished the original source, wrappers and indirect target arrays; its earlier flattened holding claim was not accepted. [CS022]

## Ordinary and wrapped stack budgets

EV894 traced the native dispatcher frame at `0x00BDB9E4` as nine saved registers (36 bytes) plus an 84-byte local area. The original branch at `0x00BDB9C` supplies the published receiver, M+0xA0, the loaded M+0x6C28 input and zero as arguments, with architectural link 0x00BDBBA0. The ordinary component tests modeled caller-clobbered conditions and both ARM/Thumb targets under the reused 192-byte register envelope; they established the scoped CPU preservation properties and did not execute the original virtual method.

EV896 initially hit the unchanged 4,096-byte stack budget at 4,112 even after completing 84 leaves and 21 commands. A second change still reached 4,176 on the wrapped maximum profile. Revision3 kept a frozen input prefix in one bounded variable-size table, moved synchronous shader request temporaries out of the parent frame, and appended final resource rows only after their individual validation. Four positive native-byte fixture paths passed at 3,888/3,904 bytes ordinary and 4,080/4,096 wrapped. The maximum input count was 85 and the final QC table held 96 entries. At maximum there was no additional call-frame margin. Source and compiled checks showed the short-lived shader request address remained synchronous, leaving the retained shader backing's lifetime open. The composed wrapper stopped at the modeled original method entry. [CS023, CS024]

EV898 addressed a bootstrapping circularity: the existing final-ready resolver could not select the private body before first completion. A separate dormant read-only resolver used the acquired-wire receipt and returned before the deeper construction path. Its 26 ordinary tests covered modes and malformed root/receipt states. It imposed exact field shapes and required external executable identity, valid held mappings, and serialized access. None of these contracts itself establishes a live hook, a new clock domain or a trustworthy acquisition from the current game. [CS025]
