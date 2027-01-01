# Resource identity, texture ingress and HD sampling

The HD experiments concern texture assets supplied through an emulator replacement mechanism. Native models, rigging, material selection and rendering resolution have independent effects on appearance. An inventory of textures and their actual reuse is necessary before deciding how much to upscale or even which asset to enhance.

## Source census and format boundaries

| Effective inventory | MH4G | MHXX 3DS |
| --- | ---: | ---: |
| Base / update physical files | 9,279 / 195 | 13,762 / 1,911 |
| Expanded members and loose entries | 94,602 | 211,951 |
| Unique payloads | 56,425 | 88,877 |
| TEX occurrences | 30,378 | 43,913 |
| Two-dimensional textures | 30,279 | 43,795 |
| Six-face textures | 99 | 118 |
| Distinct 2D bases by codec, dimensions and contents | 12,425 | 15,752 |
| All face/level references | 105,621 | 121,044 |

The census hashed all 25,147 physical files. An update file replaces the corresponding base file as a whole. Initial parsing failed on 220 records because six-face textures were treated as ordinary TEX and two loose PTX files were misclassified. The cube table starts at 0x7C, with an extra 108 bytes before it and an offset sequence for each face. PTX has its own procedural-resource interpretation. The corrected census reported zero parser errors and successful SQLite integrity. MH4G uses TEX v165 and MHXX v166 in the sampled sets. MOD v230 and MRL inventories were also tracked. Format coverage is separate from a proof of resource selection.

Two-dimensional 128² and 64² records dominate JPN. Native TEX formats 11 and 12 predominantly contain ETC1 and ETC1A4. Three and four mips dominate. Repeated data occurs heavily across environment maps and ordinary surfaces. The JPN census of both physical roots yielded 47,165 candidate keys with 16,586 repeated groups. None had differing raw SHA or mixed image shape in that census, but 879 had different material roles and three appeared at different mip indices. Reuse by key must account for codec, geometry, alpha, co-users and level identity. A single 64² environment material occurs 3,625 times. Upscaling it merely because one user appears prominent could change other unrelated surfaces.

The alternate monster path is selective. Among 186 paired diffuse members, 175 use twice the width and height in the alternate resource subtree. Eighty-eight of the 388 normal-map candidates double in size. The 3,748 field and 606 village pairs matched completely. The JPN path builder at 0x00BFB8F8–0x00BFB99C formed the alternative monster path only when the proper class and synthetic option gates agreed. This identifies a conditional path, leaving the runtime selector and actual upload identity to observation. The larger monster siblings can differ in authored image content and alpha; comparing them as interchangeable ground truth can mischaracterize enhancement quality.

Geometry and texture detail are separate. The MOD analysis counted nondegenerate 16-bit strip triples against declared faces, with both full-stream and 48-byte mesh record boundaries. Both counts matched 10,311 out of 10,437 JPN records. Header triangle totals include reusable assets and cannot be a scene triangle budget. A sampled enemy has 6,890 vertices in one title and 6,877 in the other, 43 joints each, but distinct remaps and motion payloads. Matching model or joint counts do not prove interchangeability. The pilot retained local rig, material and animation bindings. (HS003, HS004)

## Native and host upload

The JPN texture-loader route at 0x00BA6470 exercises format and allocation refusal and reaches the modeled load through 0x00BA69E0 and 0x0061FD18. An additional descriptor test follows native initialization at 0x0061EB78, 0x0061D338, 0x0061E02C, 0x0061E0D4 and 0x0061E800. Descriptor +0x54 records extent, +0x5C the last relative mip and +0x60 graphics format. These agreed with checked tables at 0x00E13010 and 0x00E13058.

| Native TEX format | PICA format | Decoder interpretation |
| ---: | ---: | --- |
| 1 | 4 | RGBA4 |
| 2 | 2 | RGB5A1 |
| 3 | 0 | RGBA8 |
| 4 | 3 | RGB565 |
| 11 | 12 | ETC1 |
| 12 | 13 | ETC1A4 |
| 16 | 9 | IA4 |

The ETC path processes 8×8 tiles as four 4×4 blocks and accounts for the source block byte order and x-major alpha nibble arrangement. The later ARM scalar oracle independently compared all 2,408 replacement-source levels and 21,140,736 pixels in all channels to the pinned CPU decode. It also checked level-biased, invalid, reversed and wrong-size cases. A mip bias of 0–3 on one large stock control selected six down to three levels. Hosting only an expanded base can therefore miss a valid upload of a smaller level.

The pinned Azahar 2127.1 source revision uses a manifest mapping new CityHash64 keys over raw upload intervals to basenames. Each PNG expands to RGBA8; row reversal on load complements dump orientation. The output folder is the base title program ID. Material allocation uses the selected custom size, and secondary levels upload to the matching level. Late callbacks check descriptor registration and current bytes. A partial guest write may align to tiles or full tiled rows, producing an interval different from the whole original level.

The initial 1080p profile uses flat h1 basenames and explicit bindings. They do not offer implicit legacy key parsing. The test requests new hashes, row reversal, separate mips and complete admitted chains. The modeled audit includes 113,706 level or face references. For 19,412,547 proper aligned subintervals of matching lengths none selected a pilot material. This excludes only the enumerated interval model. A dynamic atlas, cross-resource interval, reused cache or changed asset may behave differently. No actual guest upload sample was compared at this stage. (HS003, HS030)

## Reconstruction and pilot selection

The first pilot spans armor, weapon colors, monster colors, village and field material, faces/hair and interface surfaces. Normal maps, dye masks, specular lookup, particles and other auxiliary textures remain outside generic enhancement pending channel-specific validation. Color under low alpha needs to remain available; an initial multichannel resize lost that color through premultiplication. Straight-channel reconstruction corrected it. A second rejected pilot used BC3 at the base and BC1 on lower levels of one hair texture. Every level in a compressed chain must share a compatible format, promoting the chain to BC3 if any level requires alpha.

The 52 selections collapsed to 45 complete TEX assets and 163 levels. The early trial compared an original-size diagnostic cue, identity PNG, 2× and 4× PNG, DDS at 2× and KTX 1 at 2×. The latter two carry the same BC blocks. Alpha-aware reconstruction kept all 1,900,544 measured native threshold decisions in the two PNG comparisons. BC at equal-resolution moved 26,593 of 9,226,240 alpha samples across threshold 128, including 17,360 armor and 2,322 UI samples. This is a specific compressed-format fidelity limitation. The software decode cost and archive estimate have no direct relationship to device upload latency.

| Initial trial | PNG/BC count | Installed decimal MB | Ideal decoded/stored level payload MB |
| --- | ---: | ---: | ---: |
| Diagnostic | 16 | 0.050 | 0.348 |
| Identity PNG | 163 | 2.771 | 9.226 |
| PNG 2× | 163 | 14.722 | 36.905 |
| PNG 4× | 163 | 45.407 | 147.620 |
| DDS at 2× | 163 | 8.069 | 8.037 |
| KTX 1 at 2× | 163 | 8.059 | 8.037 |

The later 1080p pilot selected 709 sheets and admitted 2,408 levels across environment samples, starter weapons, armor, monster, faces, map, interface and results. Co-use validation rejected mixed material roles and tiny unqualified candidates. Stock and modified quest atlas identities were kept distinct. Native font paths remained until the separate font study. Independent reconstruction tests used 126 texture names outside the complete training and selection sets. The resulting bounded filters produced modest improvements over the first pilot in most groups. UI at 2× scored 25.317 dB compared with 25.333 for its earlier method. This is a downsample proxy; authentic high-frequency art and visible quality require a different test.

The FHD folder's 1080p pilot modeled 2,623 descriptors, 9,083 mip intervals, including 327 starts below original base. A warm serial software read/decode/flip sweep took a median 5.373 seconds. Ideal RGBA texel storage for all selected levels is 839,626,752 bytes. Neither figure establishes concurrent residency, frame rate, startup or area transition performance.

## Large-scale cost

After asset deduplication, the later forecast estimated 2.417 GB for Lite, 3.139 GB for Selective, and 5.378 GB for Standard installed PNG. The corresponding central 90% sampling intervals were 2.326–2.514, 3.031–3.251 and 5.191–5.567 GB. Those estimates use stratified sampling and bootstrapping. Standard's largest retained contributors are armor, weapons and monsters. These intervals omit dynamic resources, unreviewed languages, further corrections and unseen coverage. A full-game pack has not been generated. Profile alternatives should be mutually exclusive, with one selected HD family occupying the same title namespace. (HS030, HS037)
