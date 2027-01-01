# Resource structures and collision queries

## Archive ownership and reader

The first local M1 experiment identified a stage archive containing shared collision, route and item resources, and a room archive containing the visible scene. For the primary Steppe example, the title census checked 158 corresponding stage and room archives. The two western title datasets agreed at all 158 paths; 1,090 nonempty stage MOD streams also agreed between JPN and the western inputs. That agreement did not extend to every header, collision structure or material. The input reader uses separate regional full archive pins. The western game tree has localized data in addition to the shared data directory. Supplements can contain MRL and TEX without MOD or SBC. They remain independent inputs. (MS002, MS003)

The editor's qualified ARC format is revision 19. The 12-byte header precedes a directory of 80-byte entries. Each has a 64-byte name, resource type at +64, compressed length at +68, expanded length in the low 24 bits of the word at +72, and stored data offset at +76. Entry identity includes resource type as same-named entries serve distinct purposes. Accepted entries occur in nonoverlapping order. Inflation checks the zlib header, exact output length and trailing Adler checksum. The writer reuses original directory structure, inter-entry gaps, trailers and every unaffected compressed stream. An unchanged edit reconstructs its source exactly. The early successful M1 export changed three payloads while leaving 271 untouched compressed members. Later authoring writers add individually qualified size and topology changes. (MS002, MS034)

### Static scene models

MOD E6 uses a 128-byte header in the inspected files. Counts include the halfword part and material counts at +8 and +10 and the vertex count at +12. The material names, draw table, vertex stream and index stream start at the offsets stored in +48, +52, +56 and +60. Each draw record occupies 48 bytes. The count at +2 is a halfword. Material selection uses bits 12–23 of the +4 word. Stride is the byte at +10. Base vertex and relative stream offset at +12/+16 combine to locate the draw's first record. Index start and count are at +24/+28. Sixteen-bit strip indices must be within the corresponding local draw domain. The reader alternates winding on the original strip ordinal, including degenerate connectors that produce no triangles. (MS002, MS035)

In the qualified vertex formats XYZ are binary32 at +0 through +8, and three signed bytes at +12 through +14 encode packed normals. UV uses two binary32 values at +16 and +20. Eligible lighting formats have RGB bytes at +24 through +26, with the fourth byte preserved unless a separate, approved blend operation owns it. The editor maintains duplicates at material and UV seams. Source vertices can occur at the same position with different normals or other attributes. A draw's 144-byte bounds record follows the draw table and a four-byte count. The observed sphere is at +16, bounding box at +32/+48, three oriented axes at +64/+80/+96, center at +112 and radii at +128. Existing containment is retained where possible; changes outside a qualified extent are refused. (MS002, MS016, MS035)

The initial M1 sample had 64 parts, 9,062 vertices and 7,610 decoded strip triangles. In subsequent Steppe surveys, two original MODs declared slightly more triangles than the reader reconstructed: 8,556 versus 8,554 in 02, and 9,370 versus 9,369 in 04. These were pinned exceptions. A global attempt to repair the discrepancy would change original strip structure without evidence. (MS002, MS005)

Material selection uses the complemented CRC32 procedure over the MOD material name to find the MRL entry. In MRL revision 32, the checked material record is 60 bytes and the referenced texture table record 76 bytes. The preview follows selected bindings and decodes supported ETC1 and ETC1A4 textures. In the initial sample, 22 of 23 slots had a selected colour preview. Reflection textures, layered materials, texture alpha and lighting require additional interpretation. A preview binding is a reader choice and may not reproduce the complete native shader pipeline. (MS002, MS035)

## SBC collision data

The collision reader accepts the observed SBC header and constructs mesh arrays without welding parts. The header is 72 bytes. Counts are part count (+16), additional 32-byte record count (+18), link count (+20), face count (+24) and vertex count (+28). Each part is 72 bytes, including link, face and vertex ranges at +44, +52 and +60. A nonzero word at +68 historically caused the part to be excluded from the free height pass; its full role was not established. Local indices are translated by that part's base vertex. (MS002, MS005, MS036)

Links occupy 10 bytes. The first two halfwords refer to faces, with 0xFFFF for an absent second face. The final halfword at +8 gives a property-table index. A face occupies 32 bytes: three normal floats at +0, three vertex halfwords at +12/+14/+16, property-table index at +18, and directed edge bytes at +24 through +26 for AB, BC and CA. A vertex occupies 16 bytes and stores XYZ at its start. The Heaven's Mount correction demonstrated that a face and its link must agree on the property index. Editing just the face can yield the intended geometric classification in an editor while the native contact consumer still returns the previous property. (MS026, MS036)

An observed edge encoding rule in the two initial ground resources compares the opposite vertex of the adjoining triangle with the current directed triangle's plane. For nonzero marks a signed distance greater than five units encoded 4; at most five encoded 2. This matched 3,542 primary and 1,642 shell nonzero marks. Zero-marked boundaries and ambiguous adjacency are protected by the initial writer. Later mesh replacement routines rebuild links, directed marks, normals, boxes and cells as a coherent unit. The edge rule establishes the observed encoding and a validation test, with the full native action meaning unresolved. (MS002, MS036)

### Spatial lookup

After the vertex array and additional 32-byte records, the examined collision includes a grco block with identity, bounds, horizontal grid dimensions and modes. The original example had 66 × 66 cells, each storing an eight-byte count/offset pair. A pool count precedes the halfword IDs. One block then has 28-byte link-box records containing a minimum vector, an ID and a maximum vector. A 176-byte BVHC tail followed this layout. Its two sample pools had 16,643 and 14,535 entries. The original one- or two-unit face padding generated the exact cell membership. Initial safe Y-only edits preserved footprint, extrema and cell memberships, updating affected vertical box bounds. Later edits that altered a footprint or face set rebuild and validate the grid. (MS002, MS036)

Native inspection shows the registration and query paths are independent of the editor's geometric model. The following addresses identify the observed spans in each pinned update, with external immediate branch displacements masked for the structural comparison.

| Native span | JPN | USA | EUR |
| --- | --- | --- | --- |
| Stage collision registration | 0x006AD918 | 0x006C410C | 0x006C4140 |
| Registration wrapper | 0x001730D8 | 0x00173D40 | 0x00173D40 |
| Internal registration | 0x0016F5EC | 0x00170254 | 0x00170254 |
| Mask accessor span | 0x001981DC | 0x00198E44 | 0x00198E44 |
| Grid reader | 0x00D9303C | 0x00DB1A9C | 0x00DB1AEC |
| Grid construction | 0x0033D018 | 0x00345CB0 | 0x00345CD4 |
| XZ lookup | 0x0033DED8 | 0x00346B70 | 0x00346B94 |
| Cell access | 0x003F0CE8 | 0x00403178 | 0x004031A0 |
| Pool access | 0x0033F93C | 0x003485D4 | 0x003485F8 |

The grid builder reads dimensions at structure +0x38/+0x40 and derives inverse scales at +0x48/+0x50 using horizontal extents. A lookup reads position +0 and +8 and forms a row-major eight-byte cell address. The observed pool consumer selects halfword or word indices by mode. Nine registration/grid spans and nineteen query spans had identical normalized hashes. Fifteen direct query calls and selected dispatcher pointer pairs were checked separately. The comparison is bounded to identified regions and instruction spans. (MS001)

### Layer registration and query filters

The stage routine formats five collision resource suffixes. It registers them with distinct bits and writes handles at offsets that progress with a room ordinal.

| Suffix | Filter bit | First handle offset |
| --- | ---: | ---: |
| g00 | 0x001 | +0x458 |
| w00 | 0x002 | +0x554 |
| g00-shell | 0x010 | +0x45C |
| w00-shell | 0x020 | +0x558 |
| cam | 0x100 | +0x460 |

The first registration record stores the mask at +0x10, accessed through manager count +0x7C and pointer array +0x88. Native JPN conditional paths can combine primary and shell masks (0x11, 0x22) and can reuse a handle for the camera bit. Thus a file suffix is insufficient to identify a particular actor's selected surface. The query setter at 0x001975E8 stores arguments R1, R3, R2 at +4,+8,+12 respectively. Candidate paths test query +4 against record +0x10 and the next query word against record +0x14. The context carries the query pointer at +0xD8. The second filter and additional tests affect acceptance. (MS001)

The JPN height wrappers at 0x002B3B94 and 0x002B3610 request bits 1 and 0x10. The separate 0x002B3018 path requests bit 2. A segment helper accepts masks including 0x20 or 0x30. An observed vertical query uses 0x100 with endpoints raised by 100 and lowered by 3,000 relative to a supplied position. These calls justify inspecting all five collision resources. They do not establish exclusive camera or foot-support ownership. Executing the two height routines with one controlled registered floor later confirmed their return behavior for selected input points. See [placement studies](placements.md). (MS001, MS012)
