# Native framework and CRO experiments

These August and September 2026 studies concerned MH4G JPN v1.2. The R1, R2 and R3 labels here identify native CRO research stages. The later regional R1 and R2 selector studies concern 3GX builds and have their own chronology.

## Static segment limits

The exact update image has a text segment starting at `0x00100000` with initialized size `0xCCDCD4` and a mapping rounded to `0xCCE000`. The final 812 bytes are the confirmed stock executable tail. The rodata segment begins at `0x00DCE000` and ends in 3,504 bytes of page padding. This second window has read-only data permissions in the stock program. Data starts at `0x00EA0000`; the original RW allocation ends at `0x010FD000`.

The experimental ExHeader retained every original virtual address and extended the text mapping over rodata. With that particular mapping the two windows total 4,316 bytes, and an additional page of writable BSS becomes available. The latter begins at `0x010FD000`. It belongs only to the expanded BSS candidate. A zero-filled gap in the stock image confers no permission, lifetime or ownership upon a module. The expanded text initialized extent ends at `0x00E9F250` so LayeredFS can first reserve the tail where it fits its own redirection code; earlier padding reclamation left room but never established a universal injection size. ([SS012], [SS013])

The original legacy code-space conflicts motivated a bootstrap small enough for these windows, with larger modules outside the static executable. A proposed dispatcher checks magic, ABI, image identity and readiness, then admits compatible descriptors in deterministic priority/ID order. It rejects same-event recursion using an active-event mask, bounds each module's state and applies defined arbitration to conflicting exclusive results. A module with invalid bounds or metadata is skipped. The adapter retains the native continuation when framework state is unavailable. The initial design used a 64-byte payload header, 64-byte descriptor, 32-byte event header, 64-byte read-only API and 64-byte framework-state header. These were design and offline schema milestones. ([SS012], [SS014], [SS015])

## Dynamic execution route

The stock ExHeader allows the ordinary memory allocation service, which refuses executable permissions. The required self-process memory-control and cache SVCs are absent from the stock capability set. Azahar 2126 also reported ControlProcessMemory as unimplemented. This rejected the initial plan to turn allocated pages directly executable through that service.

The selected emulator route was the existing native `ldr:ro` service, using the CRS and CRO formats. The source buffers must be page-aligned private RW allocations and the mapped destinations must be free and page-aligned. The loader handles supported relocations, RX mapping and cache invalidation. Game-side builders must treat module size, ownership, relocation extent and cleanup as separate contracts. In the examined emulator the CRR/CRO hash verification was stubbed; its successful test does not establish the signature/verification strategy for real Luma3DS. An early format probe required a dummy relocation batch because the implementation touched the last external-relocation entry even at zero declared count. ([SS013], [SS016])

The v1.6 experiments deliberately advanced one boundary at a time.

| Stage | Result and scope |
| --- | --- |
| F1 | Native service acquisition and close passed in Azahar. |
| F2 initial | The emulator terminated at IPC handle decoding. The command supplied a process-ID descriptor, but the handler expected a process-handle object. |
| F2 corrected | Copy-one-handle/current-process pseudo-handle encoding passed Initialize, Shutdown, allocation and close. The earlier failure was retained. |
| F3 | The same CRS lifecycle plus an 8 KiB CRO load and unload passed before invoking an entry. |
| F4 | A deliberately inert mapped ARM entry ran exactly once, returned and wrote its expected marker. All mapped and acquired resources then cleaned up. |

These passes established the bounded one-shot call chain in Azahar. Persistent module hooks and concurrent unload were separate work. Uncertain IPC ownership called for retaining backing memory and ending the process, since releasing a buffer might invalidate a live mapping. ([SS017])

The later K2 capacity experiment exercised a 128 KiB container containing 120 KiB of RX code, including a far entry near its mapped end. The user supplied installation verification and runtime counters of 1 INIT, 32 UPDATEs, 1 SHUTDOWN and balanced 34 attempted/returned calls, plus a normal exit report. This was an isolated capacity test without gameplay adapters. Its larger mapping crossed addresses occupied by other candidate modules and could only become a resident layout after regeneration and overlap validation. ([SS018])

## Conservative production and resident hooks

Stage J4-M compacted a previously tested Life migration adapter from 852 to 372 bytes and released 640 bytes of its 16 KiB RW arena. Static RX use stayed 2,800/3,504 main and 476/792 legacy. It preserved the dedicated hook veneers and continuations. User reports covered Life recovery from the checked charged-blade and gunlance attacks, ordinary and Fast Morph, Double Charge Slash GP, returns to village, equipment changes and normal exit. An alternative J4-L static-gate approach remained rejected, so its proposed 180-byte saving was excluded from the J4-M capacity total. ([SS037])

R1-D moved two transparent diagnostic leaves into resident CRO RX. They were process-resident once published. One reproduced a native read and the other a native address calculation, each setting a private idempotent hit indicator. Offline tests exercised flags, registers, repeat INIT refusal, ongoing conflicts and long update loops. Two operator snapshots showed 417 then 2,297 updates with both hit indicators, balanced calls and no recorded fault. The user described about six minutes of play followed by normal village return and exit. This measured two snapshots and user-estimated time. Update counts neither count trampoline invocations nor measure elapsed time. Publication was sequential, and the limited resident backing strategy kept even an in-flight leaf valid. ([SS038])

## CRO R2: ownership, relocation and retirement

The R2 development reused the pinned Q8 primary core and four feature loaders. The cold, whetstone, map and heat controls already subdivided the retired diagnostic reservation of the primary 16 KiB RW arena. Simply picking another apparently free offset could overwrite a previous feature. In 13 actual-core offline scenarios, reported writes stayed inside the assigned ranges and an adjacent 24-byte canary remained unchanged through 520 UPDATEs. The second INIT deliberately injected afterward cleared the proposed owner slot in all 13 cases. That could lose the only allocation pointer if not intercepted.

The guard moved outside the old initialization chain, validates the owner and epoch, and prevents repeat INIT before the old core can clear owned RW state. The dispatch wrapper also checked that the difference between attempted and returned counts was exactly one during its call. Fifteen scenarios with mocked native allocation, file and service boundaries exercised failures, repeat INIT, stale epoch, another outstanding dispatch and rejected shutdown. The guard is a bounded reentry test, with concurrency guarantees still open. ([SS019], [SS020], [SS039])

R2 v1 dynamically published 16 hooks with the mapped 64 KiB container while keeping its old static entries on disk. The operator supplied matching installation/hook readiness, balanced calls and gameplay reports for map, tracking, climate, Life and GP. The sharpening readings reached the weapon's full value for ordinary and supply whetstones. Village return, hot-map entry and exit were normal in that regression. No measured soak duration or arbitrary-module test was supplied. ([SS021])

R2 v2 modeled returning the migrated hooks to original native instructions on disk before deleting their old veneers. Its publisher would connect those sites only after mapping, exact content admission and identity checks. The candidate removed 248 bytes of old veneer code while retaining shared gate and climate-token comparisons. It changed static used/free totals to 3,280/1,016 across two fragmented regions, with no runtime saving claimed at its offline handoff. Failed publication retained mapped backing. The connected suite covered 25 loader cases, 52 publisher fault scenarios and 1,392 route pairs. Other existing static hooks were outside this migrated group. ([SS022])

## R3: a capacity contract missed at publication

A first 128 KiB resident-adapter candidate successfully completed the loader mapping and reported its 131,072-byte size, but the operator observed failed Q9 and map features and abnormal Life presentation. The candidate was revoked. Linked execution of its exact failing path reproduced a discrepancy: the resident publisher still required 65,536 bytes. The earlier offline validation had ended at loader success, before invoking the publisher. A correct loader result was therefore insufficient to admit the game hooks.

The repair audited active size consumers individually: container size, RX extent, allocator request and minimum, file length, read completion, exact-image checker, IPC load, returned mapping size and the publisher. Equal numerical values elsewhere could represent event formats or inactive data. They were kept according to their roles. The 128 KiB final container declares 120 KiB RX. A new transaction checks all 50 startup hook identities before publication, and requires all group completion masks, successful cache results and final site readback. On a failed store or cache service it restores words only when they still match its own expected replacement. Foreign instructions leave a terminal fault. Stores are still sequential. This is a terminal all-or-rollback invariant in serialized tests. ([SS023])

The linked repair suite ran 129 connected cases including all 50 preflight conflicts and all 50 failed-store positions, plus source, owner, overlap and cache failures. An independent route experiment found that the Life presentation apply path was statically active at startup while its cleanup route was deferred. In the failed deferred-publication control the apply could set a presentation timer of 120 but its native update bypassed the timer; the admitted route decremented and retired it. This mechanism fits the user's abnormal presentation report without establishing the runtime timer or displayed cause.

The repaired candidate later passed separate operator installation verification, a paused snapshot with all 50 hooks matching, reported gameplay normality, a village/map re-entry and normal exit. The original failed artifact was retained and revoked. First-carve intermittency was a known issue outside the capacity repair. Native Luma3DS verification, indefinite stability and hot unload were also open. ([SS023], [SS024])
