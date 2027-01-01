# CTRPluginFramework, 3GX loading and hardware boundaries

## 3GX and plugin lifecycle

The 3GX container includes compatibility and target filters, executable section sizes and offsets, zero-fill size, entry and optional symbol data, and embedded load/save routines. The examined format uses the 3GX$0002 magic. A loader first finds a plugin for the application title, checks the format and target filters, then calculates mapping and heap sizes from the declared contents. The original file length includes metadata and differs from loaded memory. The framework's early process callback runs during initialization, before the user-facing menu. It is therefore part of target and hook admission. ([SS032], [SS034], [SS035])

In the examined CTRPF library the process initializer obtains title metadata and establishes the process handle, memory region information and exit synchronization before the mod's early process callback. Under the emulator compatibility path it obtains segment metadata from process-info services. On physical 3DS it uses kernel process structures, with different offsets on the Old and New models. For example, the CodeSet reference is at offset +0xB0 in the Old 3DS KProcess snapshot and +0xB8 in the New 3DS snapshot. This library also enables Core2 access only on the New model in that branch. These are framework/kernel-layout observations, distinct from game object layouts. Different firmware, available memory, CPU resources and input hardware require their own runtime validation. ([SS033])

The build used CTRPF 0.8.0, Arm GNU GCC 15.3.1, devkitARM r66-1 runtime objects, libctru 2.5.0-2 and 3gxtool 1.3-1. The source-to-binary match and dependency lock are necessary when interpreting which hook wrappers, heap allocation and audio routines actually run. The mixed compiler/runtime combination was an offline build result with its own qualification scope. ([SS032])

## Where the memory goes

The examined Azahar loader supports region sizes encoded as 2, 5 or 10 MiB. Its execution base, heap base and framebuffer reservation are separate from the game's native text and heap. It aligns the mapped executable including runtime header and zero-fill, reserves one additional bootstrap page, and then divides remaining memory into framework and dynamic storage. In the 3GX layout reviewed on Luma3DS, the runtime header is 256 bytes and executable bytes follow it. A packed-file alignment claim alone cannot establish that a loaded resource is page-aligned. ([SS026], [SS034], [SS035])

The regional R2 standalone 3GX loader replay used two archived Azahar source snapshots and executed the actual linked heap allocation, process initialization and profile selector with modeled service and allocation responses.

| Modeled R2 memory item | Bytes |
| --- | ---: |
| Packed 3GX | 3,002,640 |
| Mapped image including BSS alignment | 3,575,808 |
| Requested allocation | 10,485,760 |
| Bootstrap | 4,096 |
| Framebuffer reservation | 692,224 |
| Framework hook pages | 8,192 |
| Internal SDK allocation | 1,048,576 |
| Initial remaining capacity | 5,156,864 |

The same calculation with 5 MiB would be 86,016 bytes short. Regional R1's predecessor mapped 3,571,712 bytes and had 81,920 bytes shortfall on that allocation. These are accounting and modeled heap-admission results. Runtime allocation peaks, memory fragmentation, other allocations, loader variant policies and actual session pressure remain unmeasured. ([SS003], [SS004], [SS005])

New 3DS uses a separate linear-allocation path in the examined Luma3DS implementation. The physical base is supplied for mapping, reducing the plausibility of ordinary fragmentation, but this says nothing about a given console's returned memory permissions or GPU/cache state. On Old 3DS there is no New-model core access or extended-input capability. The reviewed 3GX headers allow configuration of block sizes, but the fact that a header can request a block establishes neither actual allocation success nor the spare memory left to the title. A universal 10 MiB candidate that passes emulator replay has no automatic Old or New 3DS qualification. The earlier single-region Modernized test used the 5 MiB profile and modeled a startup floor of 128 KiB. Console gameplay peak and suspend/resume require device evidence. ([SS026], [SS032], [SS033], [SS040])

## Runtime permission reporting and actual rendering

Luma3DS v13.5 source review found that the plugin loader requests an MMU permission change for title code. The kernel's memory query interfaces can nevertheless report original logical permissions. The New 3DS user reported a damage menu code 39. This indicated a successful covered readable mapping without an execute flag on the first guard; it did not establish the actual memory state, whether WRITE was present, or a failure to execute title code. Subsequent diagnostic work therefore separated CodeSet identity/readability from executable route selection. ([SS026], [SS027])

For the software presentation path the conservative test checks full title ID, text extent, READ and title code state, and every one of 14 original guard ranges, across nine distinct pages per region. Tests altered later original words despite the first missing execute flag, and verified refusal. An arbitrary readable stack, heap or alias receives none of this title-code exception. The rest of capture and callback ownership remains independently guarded. The actual firmware permission mismatch remains a hypothesis supported by reviewed source and the bounded status.

A second independent software route issue was diagnosed after a JPN New 3DS user found ON with a trailing 39. The earlier Azahar prototype had reported 1,205 top callbacks with zero draws when the top RGB565 descriptor carried display flags and the SDK reported three bytes per pixel. The linked replay reproduced this mismatch through the native display configuration and CTRPF packing. A later test used a callback-local descriptor correction only for the known flagged formats with the exact 480-byte stride and mismatched BPP. Twelve combinations per region matched the ordinary control in memory. Invalid stride, inconsistent formats and unrelated buffers were refused. The JPN user then reported 39-77 and normal visible damage numbers after attack. The Western replay and alternative flag case had offline evidence only. ([SS028], [SS041])

The same source review found finite extended input service sessions. The plugin isolation leaves its own extended HID initialization disabled, retaining ordinary HID while reducing its competition with the game's input and Rosalina. Whether the actual C-stick recovered on a given system requires direct observation. ([SS026])

The archived stock Azahar 2127.1 compatibility candidate used the game's native HUD renderer and GX/P3D retirement guards. The separate private emulator presenter converted guest packets into a host Vulkan draw path. Both can be tested for CPU-side contracts; the matching presentation path is essential to any visual or timing conclusion. The stock compatibility candidate had deterministic build and linked replay evidence, with its in-game continuity and performance still open at the report. ([SS029])
