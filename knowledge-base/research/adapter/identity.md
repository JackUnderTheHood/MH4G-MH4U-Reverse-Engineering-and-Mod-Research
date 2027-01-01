# Game identity and regional correspondence

## Supported program identities

The shared code target begins at virtual address `0x00100000`. The authoritative target ledger identifies each program using the entire decompressed update image. The historical JPN framework independently extracted and decompressed the update; it found 22 byte differences between that exact image and a prior analysis listing. The listing remained useful for lookup, while the extraction became the build authority. ([SS001], [SS012])

| Game | Full title ID | Update | Rounded text extent | Language routes |
| --- | --- | --- | --- | --- |
| MH4G JPN | 000400000011D700 | 1.2 | 0xCCE000 | Japanese, existing Simplified Chinese localization |
| MH4U USA | 0004000000126300 | 1.1 (numeric update 1072) | 0xCED000 | English, French, German, Italian, Spanish |
| MH4U EUR | 0004000000126100 | 1.1 (numeric update 1040) | 0xCED000 | English, French, German, Italian, Spanish |

The USA input is called v1.3.0 by a historical external version catalog despite the integration ledger calling it 1.1. The title ID, numeric update and independently checked content identify the intended input. A localized language choice does not itself identify a different executable. ([SS001], [SS002], [SS027])

## Establishing a regional binding

The first Valor regional study began with known counterparts in separate Modernized builds. For new functions it compared centered ARM instruction windows in each western executable independently, normalizing relative branch displacement so otherwise equivalent call sites could be compared. A 33-word window yielded 40 unique candidates in all three programs and a 17-word window added seven. Applied to known sites the method recovered 119 of 160 common roles, all in agreement with the established inventory. The 47 new matches used 13 different offsets from Japan per western target. Sixteen had a different displaced instruction in at least one destination.

A second pass used a 129-word window and independent candidate ranking. It reproduced those 47 and located ten more. A separately retained USA-to-EUR shift table agreed for the 57 new candidates and the 160 common roles. The lowest winning similarity score was 74/129, with a smallest lead of 67 words. Cross-reference with two local function inventories left five boundary questions. The later R2 study resolved those five through direct caller paths, local switch targets and indirect tables. The candidate ranking and function-boundary proofs remain distinct evidence. ([SS002], [SS003])

The resulting R2 binding generation checked 173 code references and 109 data references per western build, 18 displaced-instruction encodings, 57 additional Valor sites and 116 comparisons against existing host sources. Even a matching function start needs an independent audit of live arguments, native outputs and continuation. A register changed in adjacent code may be unrelated to the actual argument consumed by the hook.

One consequential correction concerned two independent object roles. The active hunter root is `0x0106C3F4` in Japan and `0x0108BB8C` in each western game. The HUD owner slot is `0x01062ED4` in Japan and `0x0108260C` in the western games. An early study treated the western HUD slot as the actor. Writer and getter traces established the distinction. GP acceptance was changed to use the actor even when the HUD was missing or stale. A readable pointer at a familiar address still requires that its object role be correct. ([SS003])

## Three-region profile selection

The initial multi-title prototype built a single small 3GX. Its host checked complete program images and manifests, and ARM fixtures supplied game identity and text extent to the same linked selector. The fixture exercised each selected native preimage and crossed title/image pairs. The selector made no gameplay writes. The later architecture added the actual regional implementation banks.

In the regional R1 and R2 designs, the loader's title list is a discovery filter. The linked selector independently tests the full 64-bit title ID, expected text extent and 16 distributed, region-distinguishing instruction locations. Those locations avoid known hook neighborhoods. An optional hook can therefore refuse a changed native word independently of target selection. Full image hashing is performed at build time. Runtime samples establish the supported profile according to their declared coverage. ([SS002], [SS003], [SS004])

The R2 build combines three specialized code banks with one CTRPF runtime and common atlas. It allocates zero-initialized regional state according to the largest bank, saving 829,760 bytes compared with separate state for all three. Only the selected bank is constructed. The second link retained relocation records; 56,971 relevant relocations were inspected, with no cross-region executable call or writable reference. Shared mergeable strings were permitted. There are no per-frame code signatures or regional patches inferred from a global offset. ([SS003])

Each title passed 22 modeled cold refusal scenarios. A refused cold selection initialized no regional bank and installed no game hooks. An artificial late identity mismatch after eight early patches prevented further installation but left the early patches in place until teardown. It is evidence for refusal at that stage and leaves hot switching between live titles unqualified. Repeated entry was also refused. ([SS003])

The earlier standalone JPN path called its damage patch routine from CTRPF's early process callback, before its title check in main. A multi-title selector therefore has to be admitted before that early callback can install any target-specific hook. Widening the title list alone would have bypassed the intended protection. ([SS002])

Open questions remain outside the checked revisions: changed executable overlays, firmware-dependent memory reports and localized resource compatibility must be admitted independently.
