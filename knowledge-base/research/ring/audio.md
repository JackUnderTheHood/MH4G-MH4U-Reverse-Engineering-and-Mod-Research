# GP-opening audio and native playback

## Tied sound identity in MHXX

The resource chain beginning at effect request 650 (kind 2) selects list 0. Main 0x00964A10 obtains the tied sound list handle alongside the effect-list handle through 0x00AE4818. Request creation at 0x00443B7C retains unique ID 650 at request +0x19C and calls 0x00401EC0. Tied sound record lookup 0x00443D4C compares typed kind at byte +0x06 and unique ID at +0x08. The owner-filtered record contains request 64 at +0x0C and event 1 at +0x0E. Virtual submission reaches 0x00443840, which reserves one of 16 sound slots and stores event/context/request at +0x04/+0x08/+0x0C. The dispatch route 0x004438F4 may call 0x003F0C58 to enqueue a manager entry. This establishes the connection to the composite visual event without successful hit contact (RS032).

A native gameplay observation supplied the corresponding common Charge Blade sound context and request 64. SRQR version 5 loader at 0x003D43EC reads 100-byte request records, and 0x003D424C builds a request-key-to-ordinal lookup. ID 64 is ordinal 8 in its particular table, whose selector is 72, bank key 0 and velocity 127. The sample search at 0x00A50FF0 uses the key range and tests selected bytes against the native selector value at 0x00A51298. The SBKR version 4 reader at 0x001937C8 supplies named sample metadata. Within key 0's 13 entries, only one includes selector 72, resolving gaxe_fx. Request ID, row ordinal, selector and sample metadata index are independently distinct. Pending parameter commands can override bank selection (RS033).

The matched sample in the original source contains 13,504 samples at 14 kHz, one channel, native MADP version 5. Its declared unpitched duration is 0.96457 seconds. A bounded listening derivative used the compressed sample with its DSP coefficients and matched output sample count. The user recognized the cue but noted an in-game timbre difference. The listening result, resolved request and sample mapping support identity. Exact native PCM, mixer gain, spatial contribution and possible layered playback were outside the original derivative's validation. No raw sample or recording is included in this study.

## V832 failure and recipient queue

The first recipient cue implementation attempted a plugin-side CSND route. V832 produced the ring in two no-contact fast morphs, normal game audio and no additional cue. Historical emulator logs identified CSND stubs and the inspected wrapper had an unfinished playback-enable body. The precise load failure popup and CWAV result remained unknown. This negative test justified tracing the native recipient sound request queue instead of declaring the sound asset wrong (RS034).

The recipient JPN sound event loop extracts dispatch kind, request object and request value from a 0x24-byte slot. Native 0x00BBF798 constructs a kind-1 command and calls 0x00BAE6A8, which checks ring capacity and retains the request object. The consumer dispatch around 0x00BB04F4 reaches 0x00BB3E64, resource lookup 0x00CC6438 and selected bank path 0x00CBE8F4. Global sound manager is 0x01037C40. The queue shape is separately verified by wrappers 0x0039D05C and 0x00BC2DC8. Native consumer execution on the gameplay thread would bypass the observed queue ownership. The result identified the appropriate game-side path (RS034).

A normal X slash captured a weapon-specific request object at player +0xDFC with 16 row IDs, 0–15. It could not resolve candidate ID 72 or 82. At a subsequent no-contact Fast Morph with `F0 = 0x2013`, player +0xE08 pointed instead to the common Charge Blade rLtSoundRequest, with 31 rows. Both IDs mapped to distinct records of mode 1, bank key 0, selector 72 and velocity 127, with a common loaded rLtSoundBank and matching selector-sample object. Availability at the GP-opening state was established; it still required actual queue acceptance and user listening (RS035).

## Why the same sample sounds different

V833 adopted native request 72, and the user heard one cue on each test, with the repeat reported synchronized. Compared with donor MHXX, the V833 cue sounded raspier. The sample payload and native DSP coefficients were identical across the two titles even though their containers and table layouts differ. Their request descriptors had different pitch and gain settings.

| Descriptor parameter | MHXX request 64 | MH4G request 72 | MH4G request 82 |
| --- | ---: | ---: | ---: |
| Bank key / selector / velocity | 0 / 72 / 127 | 0 / 72 / 127 | 0 / 72 / 127 |
| Gain pair | -6 / -6 dB | -1.5 / -1.5 dB | -2 / -2 dB |
| Pitch | +800 cents | 0 | +600 cents |
| Nominal rate factor | 1.5874 | 1 | 1.4142 |
| Nominal uninterrupted duration | 0.60764 s | 0.96457 s | 0.68205 s |

Native MHXX gain functions 0x00938B88 and MH4G 0x00BB7A74 apply 10^(dB×0.05), storing separate voice terms at +0x70/+0x84. Pitch field request +0x2C maps to voice +0x78. MHXX 0x0093CD88 and MH4G 0x00BBBBD4 perform the 2^(cents/1200) conversion after adding the bank/voice term. Recipient 0x0054EBA0 is the downstream voice rate setting. Neutral sample-bank root/variation settings match, while base gain bytes are 100 and 99. The +0x12 descriptor field participates in voice matching, not pitch or gain. This establishes native parameter interpretations independently of subjective timbre (RS036).

The V834 audio-only candidate selected the original pitch of +800 cents and gain of -6 dB through the existing recipient native queue. The user confirmed the revised first cue and repeat and chose V834. Later standalone versions retain that weapon archive and event deduplication. The replay evidence concerns request identity, authored values and delivery under tested conditions. It cannot establish exact isolated peak, native device mixing or audio equivalence at each spatial position. The original mixed AAC video did not supply isolated GP waveform attribution (RS047, RS036, RS037).

## Current combined profile

Follow [the six-profile check](../sound/opening.md) for the exact v1.2.8 resource and callback. AUF118 tests a full ring. AUF119 follows a published command into a stock voice. Neither replaces the historical listening report.

For the current lookup and lifetime checks, start at [actor selectors 2 and 5](../actor_audio/events.md). Then compare [the two command rings](../audio_publish/queues.md), [listener and attachment positions](../cue_events/position.md) and [voice outputs](../audio_publish/output.md). A matching selector in the other regions does not establish an identical request table.
