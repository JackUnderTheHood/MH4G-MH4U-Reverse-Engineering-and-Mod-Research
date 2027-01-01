# Rebuild the stand-alone Life patch

The corrected v6 IPS combines Life with Fast Morph GP v4 and Charged Double Slash GP. The original archives called the second move **Double Charge Slash GP**. The [integrated 3GX version](../README.md) changes the same instructions. Use only one of the two versions at a time.

## Build from this repository

Set `$work` and `$cfg` as shown in the [build guide](../../../docs/rebuilding.md). The private [configuration](../../../config.example.json) needs the [three unmodified game updates](../../../catalog/targets.json). From the repository root, run the following command.

```powershell
python -B tools/life.py --config $cfg --out "$work\life"
```

The [builder](../../../tools/life.py) first rebuilds the [two GP packages](../../../weapons/charge-blade/README.md) for each region. It verifies the ZIP contents and the IPS records. It then checks the original instructions and the 792-byte code cave from each Combined patch before adding Life.

The output folder contains three corrected v6 patches and one Japanese v6.1 experiment. Each `code.ips` is 959 bytes. Omit `--out` and its path to check the results without keeping any files.

An older USA memory capture differs from the corresponding part of the original game by 35 bytes. The two verified inputs produce the same Life patch. The EUR capture matches that part of the game exactly. The [input list](inputs.json) keeps the hashes and base addresses for comparison.

## Check a single version using an existing GP code cave

Use this alternative only if you already have the matching **GP-only** code cave and game program or recorded memory image. The code cave is the block of extra instructions inside the Combined patch. A complete IPS file will fail this input check.

Set `$JpnCode` and `$JpnGpCave` to the matching local files listed in [inputs.json](inputs.json). The example uses Python 3.10 or later.

```powershell
python -B equipment/honing-life/standalone/build_ips.py --region jpn --native-image $JpnCode --gp-base $JpnGpCave --output "$work\life-replay\code.ips"
```

- To check USA or EUR, change the region, **both inputs** and the output path.
- To check without writing a file, replace `--output` and its path with `--verify-only`. Choose exactly one of these options.
- To check the Japanese v6.1 experiment, add `--selector-fix` and choose a separate output. This changes only the comparison at `0x00DCDF40` and the selector value at `0x00DCDFD0`. The hardware reports for v6 do not cover this change.

The tool checks both inputs, the unchanged GP instructions, the corrected timer address, the IPS records and the final SHA-256. It rebuilds the instructions directly without running the old scripts or extracting an old Life patch.

## Check the full ZIP

Azahar and Luma3DS use the same IPS bytes for a given region. Their folders differ. The [research notes](../research/validation.md) list the corrected ZIP hashes. The [ZIP recipes](../../../catalog/kits.json) also cover the bilingual guides and layouts. You need the corresponding private resources to reproduce these packages.
