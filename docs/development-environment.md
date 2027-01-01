# Set up a local development environment

Start with the smallest setup that answers your question. The [development guide](../AI_DEVELOPMENT_GUIDE.md) shows how to find evidence. The [rebuild procedure](rebuilding.md) covers all supported profiles. The [v1.2.8 report](reproduce-128.md) follows the current combined release from its private inputs to seven verified archives.

| Goal | Minimum inputs for this route |
| --- | --- |
| Read studies, tables, case histories and field notes | A text editor. All paths in the catalog are relative to the checkout. |
| Build the SQLite database, export TSV and HTML, run the public checks or generate GP patches | CPython 3.12 with its standard library. Use a modern browser with JavaScript for the standalone viewer. |
| Recompute the three regional function maps | Python, the three decompressed programs, Capstone, Unicorn and five checked reference files from the pinned MH4UltimateDC revision. |
| Compile the combined plugins | Windows x64, Python, the three programs, Arm GNU, the private SDK and 22 local build inputs. |
| Make exact v1.2.8 ZIPs | Fresh links, 168 local resource inputs and the classic zlib writer. To generate the stores, bring the [specific earlier materials](reproduce-128.md#generate-the-stores-from-earlier-inputs). |
| Replay linked policies | Python, a verified ARM environment and four matching ELF files. Some checks also need the programs, a title tree, an equipment catalog or package inputs. |
| Build the desktop editor | Windows x64, PowerShell, .NET Framework and WPF. Extra geometry and image libraries belong to the separate terrain authoring tools. |

## Keep the workspace clean

Use an unmodified checkout with original line endings. Run commands at its root. Put SDK files, game files, the configuration, database, logs and all generated output in **private sibling directories**. Set `$Private` to an existing writable directory on a data drive. Set `$Python312` and, if needed, `$Python314` to trusted interpreter executables. Use a short path for long compiler and editor paths.

```powershell
$ErrorActionPreference = 'Stop'
$work = Join-Path $Private ('check-' + [guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$env:TEMP = $env:TMP = $env:TMPDIR = $work
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
& $Python312 -B -c "import sys,sqlite3,zlib;print(sys.version,sqlite3.sqlite_version,zlib.ZLIB_RUNTIME_VERSION);assert __debug__"
& $Python312 -B tools/check.py
if ($LASTEXITCODE) { throw 'Review the checkout before proceeding' }
```

Keep assertions enabled throughout. Use `-B` to skip bytecode caches. For an exact repeat, record the interpreter path, module versions and input hashes privately. A bare `python` command might select the other installation. Use a fresh child directory for every build. A previous output in the search path can make a broken generator look successful.

## Verified host and dependencies

The reference run used Windows 10 x64 build 19045 and PowerShell 7.6.9. These are observations from the build and test hosts. The tables below distinguish the versions used for byte comparisons from optional tools used for inspection. None of these packages are embedded in the checkout.

| Source and version | Purpose and compatibility |
| --- | --- |
| CPython 3.12.14 x64, SQLite 3.53.1, classic zlib 1.3.2 | Primary interpreter, queries, regression checks, compilers and 36 kit recipes. SQLite comes from Python's `sqlite3` module. No server, shell or browser plug-in is required. |
| CPython 3.14.7 x64, SQLite 3.50.4, zlib-ng 2.2.4 | Only the separate Japanese QoL ZIP needs this writer. Its compatibility string reads `1.3.1.zlib-ng`. Check `zlib.ZLIBNG_VERSION` as well. Keep the other recipes on the first interpreter. |
| Arm GNU Toolchain for Windows 15.3.Rel1, build arm-15.149 | `arm-none-eabi-g++` reports 15.3.1 dated 20260627. The linker reports 2.45.1.20260126. Keep the compiler, assembler, linker and binutils from this same distribution. |
| devkitPro packages, devkitARM r66-1 and libctru 2.5.0-2 | The private SDK supplies the GCC 15.1.0 headers, ARMv6K hard-float runtime objects and libraries, including libctru. An older libctru source archive in the inventory is historical. Use the checked build files. |
| [CTRPluginFramework](../THIRD_PARTY_NOTICES.md) 0.8.0, revision `a502818c7586179d320caf8e897238d3491b5a29` | Headers, `libctrpf.a` and `TestPlugin/3gx.ld`. Use the private SDK copy that matches the lock. The release uses a static link. |
| 3gxtool 1.3-1 for Windows | The SDK's packer converts each linked image using its plugin metadata. Compare the ELF before debugging any 3GX difference. |
| Windows ICU 64.2, 7-Zip 26.02 | ICU supplies Han to Latin transliteration for Japanese-build search data. The Slide effect needs the specific [Deflate settings](reproduce-128.md#what-the-generators-do) or the pinned private stream. Final kit compression is a separate step. |
| Capstone 5.0.7 and Unicorn 2.1.4, Python distributions | ARM decoding and bounded CPU replay. Check package records and the imported module locations before running local code. These tools do not model a full game, console or GPU. |
| NumPy 2.3.5, SciPy 1.16.3, Shapely 2.1.2 and Pillow 13.0.0 | Verified [terrain authoring environment](../terrain/flattened-terrain/README.md). These are separate Python distributions. Use the dependencies for the selected authoring step. |
| Windows .NET Framework, x64 C# compiler file version 4.8.9232.0 and WPF | [Editor and test hosts](../terrain/editor/README.md). The build script resolves the framework compiler and desktop assemblies. It has no NuGet restore step. |
| Chrome 159.0.8154.113, Node.js 24.22.3 and Playwright 1.62.1 | The private offline interface tests used these versions. The generated viewer needs only a local browser. It embeds its data, scripts and styles. |

**CMake, Make and Ninja.** None of the checked build routes uses a CMake configure step, a generated makefile or Ninja. No CMake version is pinned or claimed as tested. [The stage builder](../shared/build/src/build.py) calls the compiler and packer directly. The desktop script invokes the framework compiler. Adding a separate build system could change ordering, flags or library selection.

### Assemble the SDK

Use your own toolchain and SDK packages. Check the [15 non-header inputs](../shared/build/dependencies.lock.json) and [1,364 headers](../shared/build/headers.json) by relative path and SHA-256. The first list also records the archived package identities. The archives document the origins of those inputs. The expected parent of `vendor/` is `$SdkSource`. Keep the final SDK root separate from the compiler's `bin` directory.

```powershell
& (Join-Path $ArmBin 'arm-none-eabi-g++.exe') --version
& (Join-Path $ArmBin 'arm-none-eabi-ld.exe') --version
& $Python312 -B tools/inputs.py --sdk-from $SdkSource --out "$work\sdk"
```

Make an external copy of [config.example.json](../config.example.json). Set `arm_bin` to `$ArmBin` and `sdk` to the new SDK directory. Use absolute paths. Fill `code` from the [target register](../catalog/targets.json). Prepare `inputs` using the [input procedure](rebuilding.md#3-supply-private-inputs). For a full repeat, use the generated configuration from `prepare128.py`. A standard devkitPro installation may provide useful tools, but the exact mix above matters for byte equality.

The checked stage uses ARM state, ARMv6K, MPCore tuning, VFP, hard-float arguments and software thread pointers. It uses GNU C++11, size optimization and explicit include paths. The recipe disables RTTI and exceptions. Keep the per-module defines, object order, explicit runtime, symbol renaming and linker scripts. Compare pilot objects before debugging a universal link. The [notices](../THIRD_PARTY_NOTICES.md) separate references, linked libraries and resource prerequisites.

## Queries and offline verification

For the public path, build one index for repeated searches. The TSV is a single Japanese-led cross-reference. The [viewer](../knowledge-base/tools/README.md) also uses the studies, case links and independent regional starts. A database created before a table or schema change needs a fresh filename.

```powershell
$db = Join-Path $work 'research.sqlite'
& $Python312 -B knowledge-base/query.py --build-db $db
& $Python312 -B knowledge-base/tools/compare_entries.py --combined "$work\entries.tsv" --db $db --html "$work\research.html"
& $Python312 -B knowledge-base/query.py --db $db --feature case.guild --limit 5
& $Python312 -B knowledge-base/tools/startup_check.py
```

For ARM tests use a dedicated Python environment with the verified packages. A private package directory can be set in `PYTHONPATH` for this process. Do not point it at an unreviewed source tree. If a private entry check fails, inspect its inputs and version first. Replacing the expected digest defeats the check.

```powershell
& $Python312 -B -c "import capstone,unicorn;print(capstone.__version__,capstone.__file__,unicorn.__version__,unicorn.__file__)"
& $Python312 -B knowledge-base/tools/compare_entries.py --config $cfg --dc-root $Reference --out "$work\regional"
```

`$Reference` is a local copy of the [specified revision and files](../knowledge-base/regional/cross-reference/sources.json). Omitting `--out` compares the recomputation with the checked-in files. When writing a new folder, also compare its files against the existing shards, report pages and summary. Never use the newly generated files as their own independent baseline.

### Verify actual v1.2.8 links

Set `$Build` to the root produced by [the combined build](reproduce-128.md) and `$cfg` to its private configuration. Set `$KitInputs` to the 168-file private resource store. Set `$Titles` to the matching unencrypted title tree and `$Catalog` to the file whose digest appears as `catalog` in [the Pinyin rules](../equipment/layered-equipment/tools/pinyin-rules.json). The catalog is the generated Japanese `source/catalog_entries.inc`. Each command starts a fresh interpreter. Keep each JSON result outside the repository.

```powershell
$linked = Join-Path $Build 'r2v128'
& $Python312 -B tools/release128.py --built $Build --kits "$Build\kits"
& $Python312 -B knowledge-base/tools/startup_check.py --config $cfg --linked $linked
& $Python312 -B knowledge-base/tools/startup_check.py --config $cfg --linked $linked --matrix
foreach ($item in 'session_policy','recipe_policy','control_policy','reward_policy','movement_policy','damage_policy','digit_policy','packet_policy','ring_pose','seal_probes') {
    & $Python312 -B "knowledge-base/tools/$item.py" --config $cfg --linked $linked
    if ($LASTEXITCODE) { throw "Check failed for $item" }
}
& $Python312 -B knowledge-base/tools/phonetic_policy.py --linked $linked --catalog $Catalog
& $Python312 -B knowledge-base/tools/status_policy.py --config $cfg --titles $Titles --linked $linked
& $Python312 -B knowledge-base/tools/retreat_policy.py $linked --config $cfg --titles $Titles
& $Python312 -B knowledge-base/tools/ring_packets.py --linked $linked
& $Python312 -B knowledge-base/tools/soft_policy.py --linked $linked
& $Python312 -B knowledge-base/tools/cue_policy.py --config $cfg --linked $linked --kit-inputs $KitInputs
& $Python312 -B knowledge-base/tools/sound_matrix.py --config $cfg --titles $Titles
```

The first startup run samples selected problems. The full matrix repeats them and adds all recorded refusal and word-change challenges. Count the sample only once. The other checks isolate the linked policy from services supplied by the harness. Consult [the launch study](../knowledge-base/research/launch/admission.md) and [case limits](../knowledge-base/development/README.md) before generalizing. These runs require no game session, installed plugin or save.

For historical builds, build the default set with [build_all.py](../tools/build_all.py). Supply the larger resource collection to [kits.py](../tools/kits.py) and run each compression family separately. The 168 inputs above belong to the current combined profile. They do not replace every older resource. Use the [verification report](verification.md) to tell which outputs are reproducible from source, which depend on earlier material and which were only inspected.
