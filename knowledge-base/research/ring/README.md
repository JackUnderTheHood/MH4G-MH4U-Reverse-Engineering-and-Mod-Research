# Charge Blade GP Circular Effect research

This collection follows the independent investigation of Monster Hunter XX (MHXX) Charge Blade guard-point opening presentation and its adaptation to Monster Hunter 4G (MH4G). It documents the native request and particle machinery, the five-layer visual composition, the translation to the MH4G engine, and the successive experiments that established or rejected particular explanations.

| Study | Subject |
| --- | --- |
| [Request and trigger](request.md) | Effect identity, upstream motion and action state, native owner transaction and opening versus contact |
| [Resource formats and geometry](resources.md) | PEL, EFL, EAN, meshes, materials, resource identity and dependency order |
| [Particle chronology](lifecycle.md) | Generators, update age, scalar/axis factors, opacity endpoints and ownership |
| [Native shield formation and orientation](orientation.md) | Parent and attachment, matrix modes, curves, pose sampling and slope tests |
| [Materials, UV and draw order](materials.md) | Texture selection, vertex color, TEV, state restoration, visibility and native sorting |
| [Presentation and brightness](presentation.md) | Fragment and display evidence, scene filters, local emission experiments and graphics settings |
| [Sound](audio.md) | Tied sound lookup, native queue, sample identification, playback settings and listening results |
| [Integration and performance](integration.md) | Early failed admission, shared hooks, rendered-list correction, release and optimization evidence |
| [Recorded comparison](video.md) | Visual measurements, source timestamps, pose and simulation-time limitations |

The [findings index](findings.tsv) enumerates claim-level results and the [source register](sources.tsv) fingerprints the original reports and selected maintained implementation files. RS identifiers refer to the source register. RF identifiers identify individual findings. The studies are original technical summaries and preserve the scope of the underlying evidence.

An A grade denotes direct native static evidence, exact resource identity or a controlled result within the stated boundary. B denotes a limited fixture result, static inference or qualified comparison. C denotes a bounded report from play observation. U marks unresolved questions. X records a rejected or superseded claim. Grade and method should be read together. An emulator's captured GPU commands, host-rendered fragments, resolved attachments and presented frames are distinct evidence levels. Physical 3DS behavior remains outside the demonstrated scope.

The documented donor native addresses belong only to the identified MHXX 1.4 reference. Some recipient comparisons concern a specific MH4G JPN v1.2 localized code image and others the clean update image. Regional columns in the findings index are reserved for verified MH4G or MH4U addresses. The current shared implementation includes other gameplay consumers, so historical standalone test outcomes have their own scope.
