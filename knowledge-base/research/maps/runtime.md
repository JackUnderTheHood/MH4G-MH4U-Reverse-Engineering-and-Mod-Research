# Regional routing and quest lifecycle

## Regions and ownership

Normal transitions remain native. The approved terrain resource set contains 7 shared stage archives, 35 local scene archives, one enemy placement archive, and two quest archives in the regional complete master. For the switch the two quest archives become VFT1 tables. The loader's original paths remain available for the disabled branch. Common enemy data resides under the shared data directory in each title. Japanese map and quest resources use data; USA and EUR use loc/data for those members. The Japanese original quest archives are sourced from the update. The two Hollow 05 scenes and daytime Dunes 07 fall through to stock. (MS041, MS042, MS047, MS048)

The runtime is a replay-based three-hook policy. The profiles have different native literals and registers but a common behavior.

| Purpose | JPN 1.2 | USA 1.1 | EUR 1.1 |
| --- | --- | --- | --- |
| Stage archive name | 0x00BAA020 | 0x00BC17F8 | 0x00BC1848 |
| Room archive name | 0x00BAB88C | 0x00BC36CC | 0x00BC371C |
| Enemy archive name | 0x00BAB358 | 0x00BC3108 | 0x00BC3158 |
| File maker | 0x00CDF3B4 | 0x00CFCA8C | 0x00CFCADC |
| File open | 0x00635D34 | 0x0064C6B0 | 0x0064C6D8 |
| File size | 0x00635EB0 | 0x0064C82C | 0x0064C854 |
| File read | 0x00635D98 | 0x0064C714 | 0x0064C73C |
| File destroy | 0x00637C78 | 0x0064E68C | 0x0064E6B4 |
| Manager pointer | 0x00F9FB1C | 0x00FBEFFC | 0x00FBEFFC |
| Session pointer | 0x00F976B8 | 0x00FB6B7C | 0x00FB6B7C |

The selected instruction in each hook replaces one native ADR with the alternate format address in R2, restores the remaining replay-frame state and continues at site +4. Stage uses map in R3. Room uses R6 on Japanese or R7 on the western profiles. Data is admitted only if all native guard words match; a failed multi-hook attachment disables existing attached owners. The native room selection uses its own known active-stage bit mask. The enemy route checks that the session map byte at session +0xC8C agrees, avoiding stale selection when an empty stage bypasses the stage format callback. (MS043–MS046)

At the setup policy the preflight reads a 92-byte prefix from every affected ARC and checks the expected file size and its FNV-1a checksum, plus the global enemy archive. The offline transfer additionally checks each full SHA-256, archive inventory and rollback. The short runtime identity does not prove complete body integrity. VFT tables are read and checked in full when needed. A stale room, unavailable route or rejected placement must prevent activating the new terrain. (MS042, MS043)

Menu policy distinguishes the requested option and the active map selection. On the next stage setup/departure, an admitted active selection captures its stage and room mask. Later room and enemy requests refer to this mask, so toggling midway does not change the active room responses. The archived Meadow CPU replay varied the requested state across room operations while checking original versus routed format and every preserved register. It also checks stale-room failure and recovery. This is controlled native/plugin execution with mocked file services; actual game scheduling and quest transitions still require observation. (MS043, MS051, MS052)

## Reversible quest member contract

Replacing a complete quest ARC alone is insufficient if a cached v005 member outlives its archive. The switch uses a per-member mutable position-word transaction. The source member has version bytes v005 following its 0xA0 header word, bounded aligned length 0xC8 through 0x2800, quest ID at +0xC0 low halfword, and stage byte at +0xC4. The selected header words at member offsets `+0x28`, `+0x2C` and `+0x30` must agree with the record.

VFT1 contains an eight-byte header (magic 0x31544656 and count), followed by variable-length records with seven 32-bit fields. These store quest ID, stage, member length, three header words and edit count. Each edit consists of offset, original word and replacement word (three 32-bit fields). The writer and runtime require 1–50 entries per record, ascending aligned unique offsets in the member from +0xC8 through its last word. Runtime preflight also validates the target memory span. All addressed words must match one entire state before any word changes. This allows an already-activated or already-restored member to be encountered repeatedly; mixed or unrelated states are refused. (MS042, MS043)

The terrain hook uses the regional quest manager pointer. The resource slot sits at +0xD480 in JPN and +0xDC88 in USA and EUR. Its +0x64 pointer gives the backing member. Two cached tables of 27,248 and 32,620 bytes support restoring the 126 and 179 affected quests without reading those tables again. (MS042–MS046)

**Regional warning for v1.2.8.** The policy reads +0xAD4C in every region. The native quest code lives there only in JPN. USA and EUR store it at +0xAD50. A valid member can make the fallback succeed despite this mismatch. With a missing or conflicting member the result can change. See the [six-profile callback tests](../quests/terrain-policy.md) before reusing this check. (MF228, QNF031, QNF073–077)

An independent transfer tool reconstructs these VFT records from each full original and edited regional quest ARC. It checks ordered member identities, byte lengths, aligned word differences, exact forward reconstruction and exact inverse restoration. The archived Meadow release repeated 305 quest reversals per region, 355 failure/repeat cases and 53 prior Area 08 quest controls. Offline migration verified both tables and all other route bytes across three regions and two platform layouts. The physical platform state and a player's visible result are outside these fixtures. (MS041, MS042, MS047, MS051, MS052)

## Version-specific integration

The current terrain recipe is Meadow. The descriptor and plugin package must correspond to the same room data: from Terrace, each integrated result changes only the private Area 08 ARC and the plugin's associated descriptor/version/checksum. The recorded Meadow build reversed those metadata differences to reconstruct the entire predecessor plugin and its executable instructions matched. An older public-path export can alter the original archive independently of this route policy; a disabled route would then select the already modified original-path file. This is a separate interaction of file ownership and runtime choice. (MS033, MS041, MS051)
