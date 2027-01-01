# LMT animation banks and MSS sound schedules

## LMT slot directory and relocation

The examined source and recipient W14 player animation banks use LMT revision `0x43`. File `+0x06` contains a 16-bit slot count. The directory starts at `+0x08`, with one 32-bit file-relative header offset per slot. Zero denotes an empty slot. The compact clip reader inspects a nonzero header's `+0x00` track-table offset, `+0x04` track count, `+0x08` number of motion positions, and `+0x34` event-group root. The qualified body clips have 21 tracks; the helper also supports an explicitly qualified alternate count. The constant at header `+0x30` is checked for the observed shape. (BS012, BS016)

| Track record within qualified compact clip | Storage |
| --- | --- |
| Record stride | `0x24` bytes |
| Codec | u8 at `+0x00` |
| Key byte length | u32 at `+0x08` |
| Key data offset | u32 at `+0x0C` |
| Optional codec basis offset | u32 at `+0x20`, pointing to a 32-byte block |

The relocation accepts codecs 1–7, 11 and 12. Optional basis pointers can occur for 4, 5, 7, 11 and 12. Nonzero key and basis offsets must lie within the copied region, after the track records and before the event root. A key pointer of zero is admitted only with zero key length. Codec guards prevent an unexpected field from being blindly relocated as an address. Earlier motion import errors missed the separate compressed quaternion basis dependencies for codecs 11 and 12; subsequent relocation and normalized readback establish that these addresses move together with ordinary keys. (BS012, BS013, BS016)

The file's qualified event root points to four `0x48`-byte groups. Each starts with a 32-halfword list of event IDs, with unexpanded intervening fields. Words at group `+0x40/+0x44` identify the following mask/tick array count and file-relative pointer. Every group array contains eight-byte records (two u32 words); the tick counts sum to the clip's motion-position count. With the admitted compact shape these arrays form a consecutive region after the fixed group records. This check prevents a clip from appearing structurally complete even when some timed event records were truncated. Event IDs and masks still require separate action and dispatch evidence.

The [maintained copier](../../../weapons/charge-blade/valor/tools/motion_clips.py) only inserts into empty slots. It requires unique destination indices, at most 256 slots and sufficient zeroed padding before the first original nonzero clip header when extending the directory. The appended header is aligned to 16 and its copy is at most 64 bytes including padding. It preserves the copied track range's original modulo-16 alignment, applies one relocation shift to the root and every verified pointer, and updates the chosen directory entry. The relocated clip is reparsed; offsets are normalized back to source values so all reachable track/event bytes and normalized header match. Its stock prefix equals the original after masking only the admitted changed count and slot pointers. (BS012)

A synthetic single-track codec-11 case tests that both keys and its separate basis move, reappear at the adjusted offsets and carry their original contents. A historical six-step conversion used the same relocation discipline and verified 190 other decoded members against its parent archive. That comparison establishes that relocation succeeded as a local data transformation. It does not establish that every motion has the same bone layout, mesh binding, event meaning or playback in the other title. (BS013, BS025)

## MSS nested frame program format

The older W14 motion-sound reader qualifies MH4G MSS version `0x20120123` and MHXX version `0x20131015` separately. Their examined banks have a 16-byte header followed by a fixed 512-halfword index at `+0x10`. The count and slot capacity are halfwords at `+0x08/+0x0A`, and `+0x0C` is reserved. The supported index shape is the increasing record positions for populated entries, followed by `0xFFFF` for empty slots. A sorted table of eight-byte token/offset pairs begins at `+0x410`; its first block begins immediately after the table. Each following block starts at a file-relative offset and bounds the previous block. Its first word repeats the motion token. (BS017)

A block has a 16-byte header with motion token, 16-bit frame-program count, 16-bit last frame, initialization frame marker and initialization offset. Sorted eight-byte frame/offset pairs follow. The initialization offset is relative to the motion block. It points immediately after the table to the admitted four-byte initialization sentinel. Each ordinary program has a repeated 16-bit frame and 16-bit command count, followed by a word-offset directory. Command offsets are relative to that particular frame program, with the first command immediately following its last offset. Each command is bounded by the next offset or the next scheduled frame. This is a second and third offset domain inside the file. (BS017)

The checked writer retains all old token blocks, accepts explicit replacement identities only, then rebuilds the fixed index, ordered token-offset table and blocks. Exact map equality after reparse proves that each unmodified block survived and that proposed additions are recoverable. It also supports rebuilding the interior frame-program offsets after replacing an individual command schedule. In the first step conversion, an MHXX-specific sound condition had no matching target selector. The tool admitted only an explicitly checked ordinary alternative from that schedule, and later replay studied both variants separately. Sound request IDs, actual acoustic output and mixer behavior remain independent of structural or frame-program equality. See [Valor presentation](../valor/presentation.md). (BS017)

## Wider file coverage

Before editing MSS outside this case, keep both row order and duplicate tokens. The [three-region inventory](../file-types/audio.md) found repeated keys in 49 schedules per build.
