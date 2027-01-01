# When two valid records have the same epoch

## What can a saved allocation prove?

The native damage display needed a way to tell which allocation backed each resource before it used a proposed protection service. An address and a plausible size alone could match an old allocation. A second risk arose on failure. Even a perfectly formed control record might belong to another owner.

This study compares the Japanese EV1233 prototype reports with three independent reviews of the saved data. It preserves the historical results. The proposed services had no production implementation in these tests. Nothing here establishes the lifetime of a resource used by a GPU.

## Locate the allocation before interpreting its contents

The original paused capture read 2,280 bytes. Its three parts were a 680-byte initial survey, 1,088 bytes for ten dynamic roots and the inline Linear table, and 512 bytes for 32 System allocation headers. The original reviewer compared all 125 memory read transactions with the saved log. A second analysis decoded those bytes independently. The two results agreed. [CS078, CS079]

| Question | Observation | Limit |
| --- | --- | --- |
| How many roots did the 64 resolver slots name? | Eleven after removing aliases. One was static and ten were dynamic. | Fourteen deletion entries belong to a different registry. |
| Where did the control records reside? | All ten began at active System allocations. Nine used a 136-byte control layout. The Physical control used 128 bytes. | Reading all ten as 136-byte controls would overstate the required extent of one type. |
| Where did their payloads reside? | Six matched System allocations and four matched Linear allocations. In each pair the derived request size matched the parent allocation. | The correspondence holds for one captured state. |
| Could the reviewer look up a Linear allocation by address and size alone? | A free record and an active record had the same address and size. Following the active chain selected the current record. | An entry can remain in the array after it leaves that chain. |

The binding check used all ten recorded controls. The historical ARM tests included a valid input, mismatched parent, foreign control and missing or duplicate records. All 12 cases gave their expected results. The check preserved the live snapshot and hold ledger and produced no writes outside its stack during the measured interval. Acquisition and cleanup still depended on test services. [CS078]

## The first join passed its ordering tests and still wrote to the wrong owner

The first design combined a parent check, a journal and a catalog check. The original ordering study retained eleven cases. One counterexample put a 136-byte input above a 2,824-byte journal. That moved the input beyond the parent's allowed stack window. Keeping it lower fixed that layout. The 3,008-byte fixed frame included saved registers. Passing arguments raised the local peak to 3,024 bytes. The measured peak with the tested callees was 3,104 bytes. The missing services could require more. [CS080]

The independent review then supplied a different record with the same epoch as the current owner. The entry service rejected the request. Cleanup ran, and a real close routine ran inside the offline test. It wrote two words to the other record and left the current owner's record unchanged. The final quarantine result hid the mistake if a test checked only its return value. Both reports identify the same 268-byte prototype by hash. This was a failure in a design fixture. No live-game incident is established. [CS081, CS082]

## Test the repair at the two boundaries

The revised design saved a 32-byte owner snapshot. It checked the caller's identity before entering and checked the same identity again after leaving. Once entry had been attempted, cleanup had to run even after partial entry. A close that could write required the original owner to remain current and pending.

| Independent case | Observed sequence | Control writes |
| --- | --- | ---: |
| Foreign record, same epoch | Quarantine before accessing that record | 0 |
| Entry rejected after partial acquisition | Reject, leave, close the pending owner, quarantine | 2 |
| Epoch changes while leaving | Reject, leave, quarantine | 0 |

All three cases left the foreign record unchanged. The main project recorded 18 cases, including the original failure and 17 checks of the replacement. The second review exercised the same 1,008-byte replacement. These records overlap. Counting them as 21 independent tests would double-count evidence. The replacement used a 3,040-byte fixed frame, 3,056 bytes including arguments and a measured maximum of 3,136 bytes with the tested callees. [CS082, CS083]

## What remains open

A before-and-after identity comparison cannot detect every intervening change. For example, a record could be released and another record created with the same visible values. Another actor could also change the object after the final check. The native provider, the participation of other writers and an upper bound on the full stack remain unresolved. The design therefore supplies a useful failure test and a way to measure the repair. It gives no authorization to assume that a resource remains usable after submission.

See [ownership and startup](ownership-and-startup.md) for the earlier allocation constraints and [submission and consumption](submission-and-consumption.md) for the later separation between a producer and a consumer.
