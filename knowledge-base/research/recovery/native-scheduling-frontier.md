# Final native scheduling and renderer setup frontier

## Corrected chronology and a retained terminal state

The preceding R356 schedule missed the native gate after the private route. R364 obtained that gate before the B1 acquisition and preserved its separate completed chronology, then observed initial result0 and a fresh same-startup bridge result1. The result field at the initial stop was r6; treating the then-current r0 as B1's result would have changed route classification. The zero-to-one observation accounted for 289 main operations plus 19 completed gate operations. The gate stage remained separate from the legacy cursor. Forty-five shared slots completed in order, including the thirty-row intervening helper interval. The native gate and the private completion were observed in one startup, with independent proof needed for a same-native-render-invocation relationship. [CS065]

R367 directly observed the alternate initial-one route. Generation returned1, Ht returned3, and the later cold return was2. The retained Wire setup encoded 0x05000002, stage5 and result2. Workspace was phase5/fault0x300 and registry phase3/fault0. The body retained phase3, inactive, full last_result2. Its bank state was terminal/inactive with one finish attempt and return, finish_result0 and one submission attempt and return; the scope was active/quarantined and retained a successful private draw and restore record. These inspected memory snapshots differed from an all-zero/uninitialized scope. They could include prior iterations and did not directly hold the selected template-return register.

Under the intended serialized flow, retained private success followed by natural terminal failure was a strong explanation. Several later coherence, material, command-room and scope checks shared that terminal path. A simple early BA_FULL result could instead map to nonterminal skip, so this was insufficient to exclude every room failure or identify the exact first failing predicate. The new body and Wire reads matched their rechecks. [CS066]

## Advancing one native predicate at a time

R369 and R370 reached progressively later return boundaries in separate observations. The first coherent return in R369 was1 following an observed zero-to-one route. The bank state was phase3/inactive, body phase2/active/last_result1 and scope active/quarantine0 at that early stop. R370 used direct initial-one and reached the post-setup coherent return1 before its comparison. The newly qualified state and current call identity supported moving to the subsequent native predicates, with no merge of the two samples. [CS067, CS068]

The following observations narrowed the natural-path failure:

| Revision | New fact within that invocation | Still outside that capture |
| --- | --- | --- |
| R371 | Renderer+0x16C matched the selected reference; the next loaded renderer+0x174 was zero. Reaching the second stop confirmed the first comparison branch passed. | The second comparison, room/material and subsequent calls. |
| R372 | The first room return was2, the sentinel for absent shader, and the following material helper returned1. Reaching material proved the earlier nonzero room branch passed. | Material compare, post-material coherence and later room. |
| R373 | Post-material coherent return1, followed by later room return0 and a nonzero comparison shader. | The final comparison and terminal branch; exact internal room predicate. |
| R374 | Complete same-call batch-room entry and return0 with stable shader/header operands. | Direct execution of the internal rejecting branch and later outer return. |

The first two compare states were recorded before their stopped instructions executed; only later reachability in the same invocation established an earlier branch's execution. The absent-shader sentinel state in R372 and the nonzero post-material shader in R373 were compatible with lazy material initialization. Neither observation alone established the other capture's field history. [CS069–CS072]

## Local command window and upstream arena

R374 observed the batch-room call inputs and its return value in the same invocation with a preserved outer frame and inner saved call frame. The shader record fields +0x14 and +0x44 held 0 and 13. The renderer-local command cursor/end at +0x14/+0x18 were both zero. The entry base existed, the used count was zero, and the front boundary and half-capacity at +0x3C/+0x40 were both 0x1000.

The exact candidate helper then ran offline with just the captured header bytes and original return envelope. It executed 45 instructions, nine reads, zero writes and no nested calls; all 17 exit register fields including flags and return PC matched the live stop. Its first rejection followed twelve passing branches: zero available command bytes versus demand 288. The selected demand calculation comprised 192 bytes, sixteen-byte aligned size of a 28-byte prefix plus four bytes for each of 13 binding words, and a further 16-byte component. This is a strong same-input replay inference about the first rejecting branch within the candidate. The internal branch was not traced live and matching before/after snapshots cannot exclude transient writes. The outer comparison and terminal branch were not executed after the return stop. [CS072]

R375 repeated that qualified room call in a different startup and sampled the upstream manager arena at each late stop, independently of an earlier gate snapshot. Its arena base was nonzero, cursor scalar0 and capacity scalar0x28000 (163,840 bytes) in all late snapshots. Its embedded renderer still had the two zero local interval pointers, with the same shader requirements. This excluded arithmetic exhaustion of the recorded upstream arena at those boundaries. It supported a narrower explanation: local command-space preparation was missing or occurred later than the candidate's attempted admission. It did not establish the mapped full arena, a reservation permission, or a previous acquire/reset history. [CS073]

## Actual native virtual dispatch

R376 directly witnessed the nonzero native gate `0x00BDBB78` and then the dispatch at `0x00BDBB9C` before branch execution. It observed the current derived camera table 0x00E4C524, its +0x28 slot, and the selected register target `0x00AD7558` in one stable native frame. The native arguments connected the manager's embedded renderer and its loaded scene source. This established the actual virtual selection that EV831 had previously located statically.

The collector nevertheless returned a completion-unconfirmed failure. Its 45 original operation rows independently showed the two restored instruction words, empty breakpoint inventories and stopped threads, but the newer native-prefix terminal path left the inherited legacy acquisition ledger intentionally empty. An inherited completion fence expected a nonempty legacy ledger. These are distinguishable facts: the sampled native target was valid evidence, and the overall observer's cleanup/pause qualification failed.

R377 repaired the completion contract for explicitly closed native-prefix endpoints, preserving the original legacy rules and requiring independent native stage/occurrence receipts. The repeated native two-stop observation then returned cleanly with empty ownership and confirmed stopped restoration. The native occurrence ledger had two closed items; the legacy acquisition lists still remained empty. Its 45-operation chronology was independently audited. The R376 failed transaction remained failed. [CS074, CS075]

## R378–R380: the first slot and actual scene setup

The last preserved sequence used the native target's original eight-slot loop at `0x00AD7558`. R380's source-bound interval directly passed the dispatch entry, first-slot active/nonblocked conditions, zero matching group and first `0x00AD97D0` helper return1. The slot setup pointer at +0x0C was zero while the retained scene source was nonzero. Those facts motivated the natural setup caller instead of another speculative capacity change.

The same invocation then reached native setup at `0x005C6F9C`, using the current renderer, scene source and selector1. It returned to the expected caller continuation `0x00AD76B4` with the same saved frame/register identities. Across that setup call the renderer's command cursor advanced by 0x5C0 (1,472 bytes) with its end unchanged, leaving a 0x7B0-byte gap. Entry count +0x38 rose from1 to9, while base +0x34 and front boundary +0x3C remained unchanged. These field changes were repeated through the later stop. The native caller does not rely on this setup routine's return value as a success flag.

Next, the load at `0x00AD78E8` supplied a fresh nonzero native Common operand. Entry at `0x00ADCCE4` was reached in the same frame with that operand and the same renderer, before the Common prologue executed. This refuted source-null, failure-to-return and Common-null explanations for that captured interval. The original command payload and VFP registers were not captured, and the source's early-return semantics still allow incomplete setup internals. The argument/frame/route linkage supports the sampled invocation but does not constitute a generalized reentrancy witness. [CS076]

## Evidence preserved and stopping boundary

The final R380 transaction returned without observer error, with its owned restoration receipt and confirmed stopped state. The original compressed record (25,849 bytes), decoded columnar data (252,916 bytes) and losslessly reconstructed canonical representation (310,195 bytes) were pinned. The primary raw audit rejected 18 mutated-copy cases and independently reviewed the twelve native occurrences; the separate review agreed on the source/route/field transition and final restoration facts but did not independently join every individual restoration operation. This preserves the useful difference between raw record acceptance, independent review scope and the compact public outcome.

The original project ended with the Common body unexecuted in R380. In the wider archive, this remains the last sealed native capture before the native-CRO work was paused, as recorded in the [existing damage study](../damage/native-cro.md). No target session identity survives into a future instance. Gate 7 still lacks a qualified complete Common-body/render-submission and external owner/retirement chain. Gate 8 still lacks GPU execution/completion, actual pixels and stable animated 1000. Synthetic numeric output remains independent of automatically settled HP loss and the fixed visual baselines. [CS076]
