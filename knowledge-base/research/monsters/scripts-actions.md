# Script resources, schedulers and accepted actions

## Runtime resource ownership

The species-key table at 0x00EDC628 identifies the lookup key. Loader 0x00672A60 obtains the matching resource handle and publishes the payload pointer plus eight into the selected species cell. The original image's 124 first cells are zero prior to runtime publication. Reader 0x00671DFC returns member zero, the resource record, with a program-table pointer at +0x10 and separate route and ecology parameters at +0x30 and +0x3C.

The root getter 0x008FF324 can return a different program root when S+0x584 points to a custom resource. Override publication 0x0091A9E4 copies an override-record +0x5C pointer to that field; the custom program reference lies at its +0x68. Resource-key equality therefore does not guarantee identical active programs. Root replacement invalidates old cursor provenance.

Actual initializer 0x0091F810 occurs inside a larger indexed extent. It initializes S+0xB04 with the program table and enters the program/entry committer 0x00926C7C. Normal execution stores cursor +0xB08 and program/entry bytes at +0xB0C/+0xB0D. The alternate stores cursor +0xBC0 and program/entry bytes at +0xBC4/+0xBC5. Initialization selects program 0 entry 0 and may initialize alternate program F entry 0. The normal scheduler enters via 0x00922C04, the alternate 0x0092DCB8 requires a non-null cursor, and both call interpreter 0x00938B38. These are distinct cursor roles without proof of independent threads. (IS002, IS003, IS005)

See [resource keys and cursor selection](../programs/binding.md) for the later three-region replay and the [stock directory study](../programs/commands.md) for the full per-member checks.

## Bytecode representation and bounds

Length decoder 0x0091EC94 reads 146 metadata entries at 0x00FDF240. Opcodes at or above 0x92 return an exceptional length; interpreter opcode FF terminates separately. If metadata bit 7 is clear its value is the operand count. Otherwise mode 0 uses the low nibble of metadata plus one, mode 1 gives 3/4/5 operands for high nibbles 9/A/B and two otherwise, and other modes use one. Command size is opcode plus operands. The interpreter's termination opcode FF has a different role from conditional mode FF. The dispatch has 145 distinct handler addresses for 146 metadata positions.

| Opcode | Bounded role | Protocol limit |
| --- | --- | --- |
| 0x00 | Action group and ID request via 0x0093755C on the tested normal path | [Corrected alternate and special branches](../selection/continuations.md) |
| 0x01 | Descriptor author via 0x009168B0 call | Type and selector do not establish sustained ownership |
| 0x03 | Native area request via 0x0091F91C | Route operand varies from resulting room |
| 0x14 | Program 1 entry selection, B | Owning resource bounds required |
| 0x19 | Candidate descriptor path, C | Absent from preserved program portion |
| 0x20 | Program 0 selection via 0x00926C7C | Program and cursor context matter |
| 0x1C, 0x24 | Conditional helper paths | Raw field and branch facts |
| 0x3F, 0x54, 0x61 | Mode-0 tests of S+0x1F1, +0x1F2, +0x1EE | Sample timing relative to evaluation matters |
| 0x46 | Species-selector test | No species name mapping |
| 0x6F | Virtual +0xCC dispatch | Possible side effects |
| 0xFF | Termination | Separate from mode FF |

One archived arena program 1 provided 28 entry starts. Twenty-seven entries reach termination and 1,221 commands have full operands. Entry 0x1B ends on opcode 0x02 with operands missing. A [subsequent content comparison](../programs/capture.md) matched command key 40 in three archives and completed the separate stock file walk. The original owner and live tail remain open. Opcode 0x01 appears in three entries and opcode 0x19 is absent in the saved portion. The later Q19 installed resource study covers a different set of small-actor command resources. (IS001, IS003, IS017, IS036)

## Action admission, acceptance and execution

Native 0x0093864C evaluates the action mode and may record a deferred request in S+0x1CF through +0x1D1. Its mode gate is +0x1D9. Call 0x009386C0 enters the accepted-state routine 0x008F87D4; published group and ID occupy +0x1CA and +0x1CB. Typed resolution occurs at 0x008F8980. In the same caller, 0x008F8FB4 and 0x008F8FC8 invoke helpers 0x0090C548 and 0x0090FBD0 separately. At 0x0091006C the native path restores its frame and tail-transfers to 0x0066DA50 for bookkeeping. The analyzed virtual +0xBC path notifies the species object, while a Gravios example connects +0xB0 to execution. Group 7 has contextual IDs such as 11 and 18, with no universal attack category. Accepted state can precede motion and hitbox activation, and another reaction can interrupt it. (IS003, IS009, IS017)

## Transfer-index correction

The original retrieval retained 15,863 relations among the indexed scope. A textual prefix rule had classified BLE, BLS and BLT as calls. October's exact-image reclassification audited every row. Of 533 rows in that subset, 530 decode as conditional non-link branches and three remain unknown because of alignment/state ambiguity. Across the full set there are 15,328 call encodings, 530 conditional branches and five unknowns. Two aligned BL sites differ from their original symbol-derived target, with the encoded target recorded separately. All 2,379 indexed incoming relations to the 68 detailed entries have call encodings and matching targets; incoming coverage is still incomplete.

Same-caller helper stages do not imply one calls the other, and a tail transfer after frame restoration has a different return structure from a call. The raw HP and helper-final stores are ordered operations within one function. Eighteen detail cards required call-list corrections, 26 field rows merited dependency review and the 46-chain overlay preserves transfer semantics. The repairs preserve separately proved state access and prior runtime scope. Use the corrected relation overlay in the data tables. (IS008, IS009)

For a future observer, request, deferred state, accepted state, notification and executed action each need linkage to the corresponding admitted boundary. Complete liveness, ownership, coherent target generation and runtime correlation are pending for the proposed R3 action events. An accepted tuple does not uniquely recover a motion, hitbox, damage event or animation name. (IS016, IS017)
