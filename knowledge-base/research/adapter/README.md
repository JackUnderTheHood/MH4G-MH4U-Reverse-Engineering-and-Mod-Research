# Unified mod architecture and Shared Adapter

This study traces two historically different integration designs for MH4G and MH4U: a native executable bootstrap with dynamically loaded CRO modules, and a CTRPluginFramework-based 3GX with shared callbacks. Each design gives one owner to a displaced game instruction and separates target-specific code from feature policy. Their loading, memory and failure contracts differ.

| Study | Coverage |
| --- | --- |
| [Target identification](identity.md) | Program versions, regional correspondence, profile admission and regional banks |
| [Hooks and ABI](hooks.md) | Ownership, ARM replay, flags, register preservation, ordering and conflicts |
| [Native framework](native-framework.md) | Static capacity, the CRO route, staged validation, R1–R3 and failed candidates |
| [3GX loader and hardware](loader.md) | CTRPF, the plugin lifecycle, allocation model, Luma3DS and console-specific limitations |
| [Audio and performance](audio-performance.md) | Service initialization, lifecycle defect, native event audio, performance evidence and instrumentation |

[Findings](findings.tsv) gives individual claims and their evidence grade. [Sources](sources.tsv) identifies the local reports and source files by hash. Native virtual addresses apply only to their named target. Plugin and CRO allocations are described in the studies and do not enter the native address columns.

Grades in this collection describe evidence for the particular claim. A covers a direct structural determination or a controlled result supported by the checked files or execution path. B covers a specific inference or limited fixture observation. C covers a bounded user or player observation. U marks an unresolved question and X a rejected claim or mechanism. An A-grade offline result can still leave emulator or device behavior open. A successful ready marker, a successful behavior test, a normal exit and a measured performance result answer different questions.
