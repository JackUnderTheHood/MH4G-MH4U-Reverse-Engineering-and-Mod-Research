# Font atlas and localized interface

Larger display geometry cannot improve characters that still sample a small native glyph cell. The JPN font study retains the original lookup and spacing rules and rebuilds the atlas texels. Language variants use separate native resource sets. The Chinese fixture comes from the supplied translated update; the Japanese fixture is base-derived. A separate clean Japanese update was unavailable. USA and EUR have no admitted package in these HD trials.

## Native font format and routing

Both JPN resource sets name the font the same internally. They contain different character tables and distinct atlas pages. The LFD v3 header is 40 bytes, followed by sorted 20-byte glyph records. Narrow cells are 9×16, broad cells 16×16. Advances are 7 and 14 units respectively on a 14-unit line. Width occupies the low 12 bits of the word at +0x08. Read the [advance](../field_checks/sizes.md) separately at +0x0C. There are 158 narrow cells in each language set.

Each backing page has a single 1024×1024 A4 plane following a 20-byte header. Its 524,288-byte interval is the replacement identity. The eight texture intervals were checked through the native descriptor initialization and independently decoded: 8,388,608 pixels matched the CPU oracle. PNG uses black RGB and the straight alpha mask, with row reversal at host upload.

| JPN function | Checked purpose |
| --- | --- |
| 0x0023AF80 | LFD stream, page relocation and image requests |
| 0x0023AED0 | Copy the default character from U+FF1F |
| 0x00CBC594 | BMP lookup returning matching or default row |
| 0x00CE050C | Measure a UTF-16 line with the active glyph metrics |
| 0x00ACCE94 | Produce page tags, positions, extents and UV windows |

The lookup experiment covers both full 65,536-code BMP spaces (131,072 total). Chinese contains 21,706 rows over six pages; Japanese 7,484 rows over two. Default results account for absent keys, with 43,830 requests in Chinese and 58,052 in Japanese. One listed Japanese code, U+73E3, carries coordinates (4095,4095) on page 1. The atlas builder leaves this invalid sentinel untouched. It does not test which pixels or fallback would appear in play. The listed 29,190 native rows were exercised in batches for their generated leaves, including whitespace and the sentinel category.

Chinese and Japanese outlines are generated from separately pinned localized fonts, within existing cells. Metrics, advance and text decisions remain native. The two localized sets replace 28,358 outline assignments and preserve 827 original symbol assignments. Joining symbols use exact pixel replication. Unassigned areas remain at the relevant scale. The independent read-only reference survey identified three previous candidates per Chinese page and none for the Japanese two, with duplicate identifiers and differing dimensions. No previous external pack content is required to generate these replacements. (HS031, HS038)

## Spacing and effective ink

A draft passed the blank-cell border test but still produced overlapping neighboring letters. The native producer can create an 8-unit advance with a 10-unit leaf at size 8. Blank outer atlas rows alone do not ensure the neighboring ink fits. The correction reserves two native horizontal texels per side of broad glyphs and 1.75 per side of narrow glyphs before resampling, with no change to tracking. Small characters, punctuation, descenders and marks use their own within-cell placements. Region-specific weight selections are an explicit visual design choice.

For both languages, 276 nonspace adjacent pairs were tested at 8–14 units and multiple magnifications. At size 8 and 5×, the native masks had six solid coincident pairs, the initial draft had 26, and the corrected Light and UI/FHD each had none. Over 4,140 size and pair combinations there were 30 native, 80 first draft and zero corrected coincidences. Fractional-phase tests covered 66,240 combinations, giving 512 native, 1,309 draft and zero corrected coincident phases at the chosen alpha threshold. This bounds a specific overlap model; actual glyph readability, rotated text, clipping and arbitrary names remain open.

A separate set of 89 atlas windows changes selected button icons, digits, title prompt, aiming mark, unknown target and weapon/Art notices. Comparing against its own first HD parent found 821,917 output pixels in the admitted edits and 23,820,848 unchanged outside them. The native layout census resolves 22,799 named sheet references across 401 unique layouts and retains 756 unresolved entries. Reliance on one localization's asset name would be insufficient. The CPU route checks all 880 expected selector positions for two distinct language cases, while live keyboard or controller action remains untested.

The operator later observed the cyan title cue of the diagnostic HD variant. This supports a texture hit of that cue on the tested JPN setup. It does not establish loading all eight font pages or the HD03 assets. (HS025, HS031)

## Map seams and Arena lettering

The follow-up HD stage targets ten single-level sheets associated with eleven layout variants and other shared UI families. It refines winning/losing marks, special rank masks, localized signs and paper, destination seals, cloud, the two-part world-map image and 98 emblem cells. Four sheets are inherited from the previous HD trial, and six keys add new images. The ten replacements are 4× per axis. Four inherited sheets preserve the predecessor's output outside the targeted windows.

The world map is stored in rotated parts. The measured first rectangle is (0,0,256,186), followed by a rotated second rectangle (0,189,187,68) with a one-row offset and an authored end beyond the physical sheet. Reconstruction clamps the extra edge and repacks only defined pixels. An opposite rotation dramatically increased the edge metric. A global residual correction improved the wide join but damaged native width sampling; tapering that correction over two source samples improved the combined tradeoff.

All 66 tested bilinear seam scenarios reduced the parent mean difference. At projected width 1,011 and zero phase the original, HD02 and HD03 metrics were 6.82856, 7.71500 and 3.34388. At 324 pixels they were 8.77784, 9.87273 and 8.78299. The improved join exchanges some downsample agreement for continuity, with no live judgment of appearance yet.

Emblem contours preserve transparency, threshold silhouettes and cell boundaries. Across the 784 sampled corners none gained stray content. The final selected reconstruction reduces the composited mean errors on dark and light backgrounds from 0.817119 and 0.825163 to 0.162171 and 0.336269 respectively. A preceding attempt worsened the light comparison, demonstrating the importance of both backgrounds.

The Arena glyph investigation combines the actual local message tables with the native producer. Three category captions are supplied at JPN slot 3 and selected by native handlers. Actual category label lengths are 8, 9 and 5 Japanese, 6, 4 and 2 Chinese. Sixteen ordinary quest records are read through 0x00A60730 and the native resource lookup reaching 0x0016A910. Title processing at 0x009DCDD0, 0x00ACDD50 and 0x00ACC604 emits the leaves. Each expected tag and UV rectangle was compared with its native LFD cell. Reusing placeholder lengths was rejected. An artificial nine-offer case also exercises a one-row final page.

The test has 116 list and 56 category samples in eight routes, covering the 51 Chinese and 65 Japanese distinct glyphs. Rightmost title edges in the fixture are x=79.335 and x=91.635 within the list rail ending at x=153. Each referenced font rectangle has nonempty alpha in the applicable HD variant. The result provides CPU-side evidence that the actual ordinary names and three categories can reach the respective page. Arbitrary downloadable titles, right-side explanations and the final raster remain outside this bounded check. (HS032, HS036)
