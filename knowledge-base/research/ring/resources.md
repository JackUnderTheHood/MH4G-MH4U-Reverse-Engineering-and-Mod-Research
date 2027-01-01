# EFL, EAN and native model resources

## Format admission and corrected offsets

The MHXX native EFL reader at 0x0024BD54 checks EFL magic and version 0x30120306. Payload length is 0xD00, beginning at file +0x30; the complete resource is 0xD30 bytes. The packed header +0x10 has low half 5 and high half 4. The low half drives the record loop at 0x0024BB34, which consumes five source records of 0x10 bytes each and creates 0x38-byte runtime records. The high half describes the independently compact transform namespace rather than five additional particle rows.

Each row has a type-5 model token. Its high 24 bits are byte offsets relative to payload start, not file start. The resolved descriptor contains its full model name at +0x50. The original arithmetic reached a name fragment instead of the full name, and the early DTI label was corrected by reading the class name pointer at DTI +0x04. The class names are rEffectStrip at 0x00DC2570, rEffectAnim at 0x00DC2550 and rEffectList at 0x00DBBD88. Consequently the first row token's resource load at 0x0024BBC4 is strip-typed. The rEffectAnim allocation factory identified in that source did not furnish an instance playback routine (RS003, RS004).

Type-5 model parsing at 0x0024B408, including the 0x0024B528 branch, resolves the descriptor +0x138 low offset relative to the descriptor. Only source row 1 has a nonzero EAN reference, naming cm100_032. The native EAN reader at 0x0024AB14 admits version 0x20120224 and a 0x80-byte payload following a 0x10-byte header. The first two payload words establish a table offset 0x20 and four 0x18-byte records that span the remaining file. Their signed origins and unsigned dimensions form four 16-by-16 rectangular regions. Their float rectangles span adjacent integer UV periods. Node state reads those records via 0x003938B0 and 0x0064EE40. That is an animation/texture coordinate association with one pointed-annulus row. A global scale-curve interpretation was rejected (RS004).

## Five-layer resource identities

The following table retains serialized source row order. Later experimental MH4G operational order maps to source roles [3, 2, 0, 1, 4]. Observed terminal draw order remains a property of each action and its native sorting.

| Source | Model family / selected ID / mesh / material | Vertices / triangles | Surface role | Texture dimensions and alpha |
| ---: | --- | --- | --- | --- |
| 0 | cm100_000 / 11 / 0 / 0 | 150 / 192 | Smooth annulus | 64 × 64, vertex alpha |
| 1 | cm100_000 / 0 / 1 / 1 | 97 / 128 | Pointed annulus | 64 × 64, texture alpha, EAN |
| 2 | cm125_001 / 0 / 0 / 0 | 136 / 192 | Central bowl | 32 × 32, vertex alpha |
| 3 | cm100_000 / 50 / 10 / 3 | 34 / 32 | Horizontal flare | 64 × 64, texture alpha |
| 4 | cm120_029 / 0 / 0 / 0 | 69 / 84 | Cross highlight | 16 × 16, vertex alpha |

The mesh/index count is a selection identity, not a count of visible particles. Native MHXX 0x0067DC78 and 0x00AE44A0 participate in mesh selection, followed by 0x008718A4 and its material dispatch. The cross uses one selected mesh. Early previews wrongly included another cross mesh. Another correction repaired triangle-strip winding by toggling parity before emission, including restart handling. This did not alter vertex positions. Source geometry confirms that the three annular/bowl body meshes are curved. The flare includes multiple planes while the cross is planar. The full native shader does not expose the opaque silhouette of each entire mesh because texture and vertex-weighted alpha select which parts contribute (RS004, RS005, RS057).

The native donor observed index-count identities for operational roles 0–4 are 65, 246, 288, 209 and 121. A strip count differs from triangle count. Role mapping is established through resource and selected vertex input, not just matching a number.

## Early MH4G feasibility and dependencies

A first isolated carrier used an existing MH4G type-5 descriptor and an occupied native ID 28 resolving to a 13-vertex flare approximation. The original archive had 16 rows and seven transform groups. A conservative one-row experiment retained the complete original payload, copied the selected row into the one-row table, retained all seven transform offsets and left opaque data in place. Forty-one bytes changed. Native references distinguish high-24 packed row roots from plain transform-table offsets; the latter are interpreted from a different table following the row array. Native material and geometry paths for the selected carrier were independently checked. This validated serialized structure and the approximation, with no claim of complete MHXX silhouette or resource registration (RS012).

Five private resource sets were later assembled into four typed dependency groups. The pointed annulus had an independently verified 97-vertex/209-index carrier and texture; smooth annulus/cross used two distinct material identities within a shared model family. A common carrier then serialized all five operational rows and nine transform groups, using exact qualified roots where available and retaining only established inter-block relations. The resulting object could be reparsed. It still needed real resource registration and one owner request. The first dependency layout, common EFL and earlier isolated flare were separate feasibility stages (RS013, RS014).

In V829 r2, the new EAN was resolved structurally but followed the consuming EFL in the archive. The target row requested its name and received a null pointer. Native JPN 0x00239A6C sets dependency status 8 on that branch, and 0x00AE7C44 sets owner generator failure. No GP ring was seen. A minimal r3 intervention moved the EAN ahead of its consumer, preserving all 191 raw and compressed resource payloads and the 189-entry prefix. The old archive failed the new dependency order control, and the later five-layer capture admitted the resource. This corrects an admission failure rather than changing geometry. Other tests of typed resource ordering and early preload during the same project support the dependency-first requirement (RS028, RS047).

The pointed layer's imported EAN is a 144-byte resource with recipient version 0x20100924 and its original four frame rectangles, flags 9, channel 1, first frame 0 and a rate of approximately 0.32. V830's archived observation qualified equal clock/UV-base inputs at matching counters 1, 3 and 5. Repeat S/T samplers make a pure integer-period shift sample-equivalent if the eventual coordinates retain that periodicity. The observed CPU branch 0x00341BB4 → 0x00341C74 → 0x00CC3118 adds staged EAN offsets; the alternative direct-base route was not selected by the captured flags. These establish a native path and limited equivalence, with sampled output at all ages still requiring separate evidence (RS029).
