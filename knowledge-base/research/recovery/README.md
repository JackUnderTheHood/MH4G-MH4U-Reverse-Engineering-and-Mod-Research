# Later native damage-display CRO investigation

This collection covers the independent Japanese MH4G v1.2 native-CRO project after the first fixed and manually supplied numbers were displayed. The chronology follows the successive attempts to produce one four-digit synthetic animation using the accepted gold font, fixed placement and native renderer. The reported stable 123, contribution 39 and static synthetic 1000 remain the visual baselines. The broader [damage-display study](../damage/native-cro.md) and [renderer studies](../renderer/README.md) establish those earlier results and the initial immutable-bank design.

| Study | Scope |
| --- | --- |
| [Reducing retained animation storage](memory-and-cache.md) | EV546–625, exact geometry, consecutive keys, cached commands, native initialization and delivery boundaries |
| [Timing and cold CPU composition](cold-composition.md) | EV576–896, sampled native ordering, typed constructors, resource inputs, initialization, private delivery and stack limits |
| [Ownership and actual startup inputs](ownership-and-startup.md) | EV940–1233, full extents, font population, System fallback, protected material writes, cold completion, durable receipts and mapping dependencies |
| [Parent allocation and owner identity](owner-lifetime.md) | EV1233 independent binding checks, two prototype revisions, cleanup and stack counterexamples |
| [Live material and generation qualification](material-and-generation.md) | EV1233 r75–R307, route mismatch, observed returns, canonical material value, diagnostic identity and result plumbing |
| [Private submission and external consumption](submission-and-consumption.md) | EV1233 R312–R356, native reservation/entry commit, private handoffs, mismatched consumer, natural-renderer failures |
| [Final native scheduling frontier](native-scheduling-frontier.md) | EV1233 R364–R380, terminal-state localization, room admission, renderer setup and Common entry |

[Sources](sources.tsv) identifies the saved first-party reports by exact file SHA-256 and [findings](findings.tsv) indexes individual claims. CS references in the studies resolve to these source rows. Native program addresses, where given, concern JPN v1.2. Region equivalence is unverified throughout these later studies.

Grades describe the particular assertion and its method. A denotes an exact selected-file instruction/layout, a directly witnessed CPU result, or a documented source fact within its stated interval. B denotes a strong source- and observation-backed inference. C denotes an explicitly conditional or synthetic execution result. U is unresolved, and X identifies a contradicted interpretation or failed acceptance contract. Retained reports sometimes use their own grading conventions, so the grades here are scoped separately. Exact memory words sampled during one stopped invocation establish the captured facts, while addresses of transient objects and resource ownership need renewed evidence. Reference counts, returned CPU functions, accepted diagnostic transactions, retained native command entries, selected consumers, GPU completion and visible animation are different evidence layers.

The source reports preserve failed builds, incomplete analyses, stopped experiments and later corrections. This is a research chronology of those findings and their limits. It includes no operating procedure for the archived instruments, no session-specific identities or pointers and no installation recipe. The later native animation remains unverified.
