# Build inputs and profiles

Use [the stage tool](../../tools/stage.py) from the repository root. For example, this command lists the source files for Japanese Modernized. It needs no game files and compiles nothing.

```sh
python -B tools/stage.py --profile modernized --region jpn --map
```

There are six profiles for each title. The [complete build](../../docs/rebuilding.md#4-compile-the-plugins-and-life-patches) checks all 18. The [1.2.8 route](../../docs/reproduce-128.md) checks three pilots, four links and optionally seven exact ZIPs. Its Japanese stage also inserts two generated private Pinyin tables. Q22 source fragments stay with [QoL](../../qol/src/q22/).

The [build records](../../catalog/stages.json) select each file directly or apply a series of unified diffs to an earlier version. The key is the SHA-256 of the resulting file. The [private input list](../../catalog/local-inputs.json) gives each missing file's size, checksum, purpose and the builds that need it.

When compiling, the stage tool prepares a fresh folder with the source, local configuration and matching game program. It then runs [build.py](src/build.py) there. Running that driver directly in this directory would leave it without the files it expects.

The [dependency list](dependencies.lock.json) records the compiler, original SDK packages and 15 build files. The [header list](headers.json) records 1,364 headers. Use [the collector](../../tools/inputs.py) to check the required files in your local SDK. The archived download names explain where the files came from.

Preserve original line endings. A small edit can affect several builds through a shared source file. [Check which builds use it](../../docs/updates.md) before editing.

[Build instructions](../../docs/rebuilding.md) · [Libraries and resources](../../THIRD_PARTY_NOTICES.md)
