# Third-party references and notices

See [Credits](CREDITS.md) for the people behind the mods, research and libraries. This repository includes our source code, research notes and build instructions. You supply the SDK and game files separately.

## What the layered equipment comparison showed

We studied the English USA release of MH4U Layered Equipment v0.48. An early prototype used three menu node names we saw in that mod. The original game already spaced its rows 18 units apart. Our released menu uses different node names.

We compared the compiled v0.48 plugin and lobby menu with Modernized 1.2.1. The two mods share short ARM instruction sequences and some English terms. The 296 identical files inside the two English lobby archives also match the original game. We found no match for the other mod's custom menu layout, complete added controls or distinctive code for layered equipment. The v0.48 archive contained no source files, so this review could not compare source code line by line.

## Research revisions

We used these projects to identify functions and check where they start and end. The upstream source trees and address databases stay outside this repository.

| Project | Revisions recorded in the research notes |
| --- | --- |
| [mhvuze/mh4u-decomp](https://github.com/mhvuze/mh4u-decomp) | Earlier comparison `b764abdc5704527871c1dd1338c3db2a7c0d157e` and later equipment review `f90ea9a4ed0275c43145c284307f6189ecd523e3` |
| [CompaLarios18/MH4UltimateDC](https://github.com/CompaLarios18/MH4UltimateDC) | `68251476c441ef0c716967b8345f1b89988dc3c8`. The research notes record GPLv3 or later for this revision. |

The [function cross-reference](knowledge-base/regional/cross-reference/README.md) links to the MH4UltimateDC reference files at the revision above. We compared the three local programs separately. The [input register](knowledge-base/regional/cross-reference/sources.json) lists the digests of the five upstream files used for comparison. The external files, upstream code and game images remain outside the source candidate.

## Libraries used by the 3GX plugins

The [build script](shared/build/src/build.py) links the CTRPluginFramework and libctru static libraries. The [SDK file list](shared/build/dependencies.lock.json) records the versions and checksums. The license texts below are the copies used for this project.

| Library | How we use it | Notices |
| --- | --- | --- |
| [CTRPluginFramework](https://gitlab.com/thepixellizeross/ctrpluginframework) 0.8.0, The Pixellizer Group | Plugin interfaces, headers, static library and linker script. Source revision `a502818c7586179d320caf8e897238d3491b5a29`. | [Original terms](docs/notices/CTRPluginFramework.txt). The SDK also references a 6×10 font from Linux. Check its terms before distributing a plugin. |
| [libctru](https://github.com/devkitPro/libctru) 2.5.0-2, devkitPro and contributors | Access to 3DS system services. The compiler uses the headers and links the library. | [License from the v2.5.0 README](docs/notices/libctru.txt) |
| [libcwav](https://github.com/PabloMK7/libcwav) and [libncsnd](https://github.com/PabloMK7/libncsnd), PabloMK7 and contributors | Audio libraries listed in the CTRPF package. The exact revisions in the prebuilt library are unknown. | [libcwav terms](docs/notices/libcwav.txt) and [libncsnd terms](docs/notices/libncsnd.txt), including the csnd and wxWindows notices. Earlier links used [mariohackandglitch/libcwav](https://github.com/mariohackandglitch/libcwav) and [mariohackandglitch/libncsnd](https://github.com/mariohackandglitch/libncsnd). |

## Tools and data you supply

| Tool or resource | Use and limits |
| --- | --- |
| Arm GNU 15.3.1 for Windows, devkitARM r66-1 with GCC 15.1.0 runtime files, 3gxtool 1.3-1 | Compile, assemble, link and package 3GX plugins. The SDK checks cover [1,364 headers](shared/build/headers.json) and [15 other files](shared/build/dependencies.lock.json). Check the terms for each runtime included in a build. |
| CPython 3.12 and 3.14, zlib and zlib-ng | Build and test tools. [Each ZIP recipe](catalog/kits.json) specifies the compression library needed to reproduce its bytes. |
| NumPy, SciPy, Shapely, Pillow, Capstone and Unicorn | The [terrain tools](terrain/flattened-terrain/README.md) use optional dependencies for geometry, textures and offline ARM tests. Capstone and Unicorn also support [regional analysis and controlled CPU replay](docs/development-environment.md). Supply the packages separately. |
| Windows, .NET Framework and WPF | Build and run the desktop terrain editor. |
| 7-Zip 26.02 | The [resource generator](docs/reproduce-128.md#what-the-generators-do) uses an external Deflate encoder for one compressed stream. No encoder binary is supplied. |
| Windows ICU Han-Latin transliteration | The [initials table](equipment/layered-equipment/tools/pinyin_initials.txt) helps players search Simplified Chinese names. The [full Pinyin generator](equipment/layered-equipment/tools/full_pinyin.py) uses the system transliterator and local corrections. Keep the generated name index and composition table private. Review the initials table and corrections before release. |
| Azahar, Luma3DS, GDB and Ghidra | Earlier testing and research. This repository contains no emulator, debugger installer or full game disassembly. |
| Fontworks UDKakugoC80 Pro B | Reference for the damage digits. The font, digit atlas, glyph measurements and mesh stay private. Check permission or replace the derived assets before distributing them. |
| Capcom game files and existing translations | Local data for menus, motion, terrain and tests. The source tree includes our multilingual menu labels. Game programs, extracted files, models, audio, name tables and translation packs stay private. |

## Before sharing a build

The P7 packages included notices. The complete Modernized 1.2.1 archive contained 30 notice and license files across six installations. The 1.3 archive omitted them. Local rebuilds reproduce both versions as they were. For a new distribution, check which libraries and assets it includes and restore the notices that apply.

The [MH4G / MH4U Mod Research License 1.0](LICENSE.txt) applies only to covered original work. Third-party licenses and notices remain in effect. Check the [review for each component](docs/clearance.md) before sharing a build.
