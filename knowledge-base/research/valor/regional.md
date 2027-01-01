# Regional qualification, loader profiles and official v1.2.8 package records

## Candidates and verification boundaries

R2 consumes the approved JPN test.119 standalone build. Its parent lock identifies 238 Valor source inputs. A unified source workflow produces three region-specialized banks; the release constructs one bank according to the current title. The study admits MH4G JPN update 1.2 and MH4U USA and EUR update 1.1. It uses native addresses checked against each corresponding local image. The Western port audit checked 173 code references, 109 data references, 18 displaced instruction variants, 57 extra Valor sites and 116 comparisons against existing Western host implementations. (VS014)

The native profile references distinguish the local actor pointer location, JPN `0x0106C3F4` and USA/EUR `0x0108BB8C`, from the battle HUD pointer location, JPN `0x01062ED4` and USA/EUR `0x0108260C`. The original Western host description conflated the two. R2 separately checked the actor writer and getter, including missing and stale HUD states. This matters to publication of the guard effect and validity of a local actor in the gameplay controller. (VS014)

Five region-independent roles required extra boundary work. The table lists independently checked native entry addresses followed by replay site addresses. A replay site can be the entry or an instruction inside its containing function. The regional boundary record checked branches or indirect table entries before retaining each assignment. (VS029)

| Role | JPN entry / site | USA entry / site | EUR entry / site |
| --- | --- | --- | --- |
| Effect unregister | `0x00C2EC70` / `0x00C2EC90` | `0x00C49D20` / `0x00C49D40` | `0x00C49D70` / `0x00C49D90` |
| Primary phial effect path | `0x00C60C68` / `0x00C61180` | `0x00C7BD10` / `0x00C7C228` | `0x00C7BD60` / `0x00C7C278` |
| Physical shield tier | `0x00CA7DBC` / `0x00CA7F0C` | `0x00CC2E64` / `0x00CC2FB4` | `0x00CC2EB4` / `0x00CC3004` |
| Sheathe part processing | `0x00345F58` / identical | `0x0034EBF0` / identical | `0x0034EC14` / identical |
| Step sound condition | `0x003C885C` / `0x003C8FCC` | `0x003D9B50` / `0x003DA2C0` | `0x003D9B78` / `0x003DA2E8` |

R2 installs eight early and 214 menu-phase hooks in the admitted clean title. The inventory contains 217 common roles, five JPN-only and five Western-only roles. The shared player clock uses one update owner for the local controller. Code and regional addresses are resolved at link time. The bootstrap checks a full title identity, expected text size and sixteen region-distinguishing native words, then performs separate site checks. Each title had 22 synthetic cold-refusal cases where no bank or game hook was initialized. A late-identity mutation after early patching refused further installation; eight already-owned patches persisted until teardown. This is a controlled refusal rather than supported live title switching. (VS014)

For R2 Azahar, the packed file is 3,002,640 bytes and the mapped image including BSS and alignment 3,575,808 bytes. The 10 MiB allocation leaves 5,156,864 bytes after the documented reservations. Under 5 MiB the same calculation is short by 86,016. Region-specialized Luma builds subsequently used individual 5 MiB images rather than the three-bank universal binary. (VS014, VS013, VS024)

## R2 qualification results

The offline R2 matrix compared 23 combat groups across the three titles. Nineteen matched directly; four required explicit regional mapping of the known native object, camera, effect and table references. Other evaluated fields had to agree. Per region the native/linked study covered 240 Art activations, 162 step guard threshold cases, 136 spin cases, and 180 new Hybrid lateral-step cases. The controller supplement exercised 464 sequences across four layouts. This establishes parity for documented scenarios. R2's manual card begins with every runtime result pending for all three titles. (VS014, VS015)

The source and target tests compare instructions and CPU-side state, including the GP effect callback. Model draw scenarios in the tested R2 and official baseline tallied 1,230 instructions across eight cases; ten render-submit scenarios totalled 1,508. These counts characterize the linked calls with supplied inputs. User-visible timing, loader memory pressure and frame pacing remain runtime work. (VS014)

## Official 1.2.8 and same-version wording refresh

Version 1.2.8 integrates the existing regional Valor feature with outfit storage and Guild Quest capacity changes. The official release notes describe 40 outfits, separate looks by weapon type, independent layered-armour dye, and 100 temporary / 30 registered Guild Quests. These are release integration features; the notes do not attribute new Valor combat mechanics to them. The historical project status identifies the subsequent localized Item Box wording update within the same version. Source composition, menu-pointer checks, linked regression and package verification passed offline. The shared Azahar plugin and the Western console binaries changed. The Japanese console installer and all ROMFS assets remained byte-identical across that wording refresh. (VS022, VS026)

This release's Azahar manifest identifies one universal plugin with SHA-256 `7c1cb6f0479241f11ff4ef08ffb66be861c10bf1cdc8adbae812506a8d85775b` and a 10 MiB allocation. The Luma3DS manifest identifies three distinct single-region 5 MiB images and their digests. Their qualification explicitly records no live game or hardware testing of the localized menu. (VS023, VS024)

This study rechecked all six official standalone ZIP digests, confirmed exactly one embedded plugin per ZIP and compared the decompressed SHA-256 of all 560 file members to the corresponding manifests. The actual and recorded member sets matched. It also checked the official Japanese two-platform archive digest. No file was installed or modified. The following table identifies the verified actual ZIP contents. (VS023, VS024, VS025, VS027)

| Platform | JPN | USA | EUR |
| --- | --- | --- | --- |
| Azahar ZIP SHA-256 | `aef5707caf76c61c12e10cb82b22a6c74e07ad268bc37cd1e31fff7d90412485` | `87f5c2615b8d1df8b8f9ff2f0279a4996b1d0e95b1365fd9335432e11f80667b` | `489e8c7c7b48483aabf8918936f0f3a05d51021f14fbea4aeaa7186b1d82a0a4` |
| Luma3DS ZIP SHA-256 | `93577b756778267ccff6272c22401db685b188c94cbceedbe867e53259ca5fb8` | `d250b25522c47cc14dfb6ddffe12564181c108f3f79eea33f4f6c755d6382b8c` | `eb7a426b010dd77c34ccc79bc6e985343a423d50bab69a04932238e421697957` |
| Luma3DS 3GX SHA-256 | `db160d28b291016063477a54b0789a756546588747ca65929c6e61767052d91f` | `613702b38ae8a37c78b6f332c42cda3d4cc822de1bd01ae5b63a76ce0625bfb3` | `d8bae721c3aca27bbd9acbbed2a9bcaf4ef40429aca53c97541e2c5fa24c12af` |

The JPN combined digest is `db0414ce15fd62b2a123276e01a8023aa41ab845ec401ea18d9d89385da3e120`. Its manifest references the two JPN standalone digests, and records 132 members. This check confirms the exact release archive identity. The wording change's historical qualification still does not establish behavior on a running system. (VS025, VS026)

## Remaining validation

The manual R2 card starts with clean cold launch, START menu, Item Box, then a local quest before individual combat checks. The candidate expected both style gates, six step directions, ED II/III loop, guard and sheathe, independent Arts, and the contact-dependent Hybrid sidestep route. Those observations require each matching game/update/platform and language. The source and regional fixture counts cannot extend them to other revisions. (VS015)
