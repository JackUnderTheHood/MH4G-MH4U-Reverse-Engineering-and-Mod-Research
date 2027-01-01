# Follow the GP cue through the combined release

**The v1.2.8 callback requests 257.** The older experiments used 72 and 82. In the verified Japanese and Western W14 inputs, all three requests reach the same sample identifier through group zero, selector 72 and velocity 127. They differ in their request parameters. The two Western archives have the same donor digest.

| Request | Gain inputs, dB | Pitch term, cents | Use |
| --- | --- | ---: | --- |
| 72 | −1.5 and −1.5 | 0 | Earlier native experiment |
| 82 | −2 and −2 | 600 | Second native candidate |
| 257 | −6 and −6 | 800 | Combined GP cue |

Read [the original history](../ring/audio.md) for the MHXX comparison and the separate user listening result. These tests do not generate audio.

## Check the evidence in order

1. [The private input recipe](../../../integrations/valor-flattened-terrain/resources.json) identifies the two W14 donors. Both checked common tables have 78 requests. ID 257 is ordinal 31. The resolved bank has five groups and 52 loaded sample entries. The first group has 14 entries, of which index eight meets the tested range.
2. The linked `Submit` in [the shared implementation](../../../weapons/charge-blade/shared/src/gp_circular_effect.cpp) rechecks the player, animation, flags, resource paths, class identities, instruction guards and dependencies. Use [the opening sample](../../../weapons/charge-blade/shared/include/gp_opening_detector.hpp). The pending-event helper has its own input with an additional leading identity field.
3. The [test](../../tools/cue_policy.py) calls the symbol in the correct region of each pinned ELF. It compares the native arguments, including both zero stack words. Each profile runs 233 linked calls. There are 140 read failures tested one at a time. Nine refuse the opening, three the manager, 79 the request, 32 the bank and 17 the sample. Four additional controls change one final identity after a successful first check.
4. A failed attempt consumes that generation. The same generation does no work, even after the dependency is repaired. A later generation can recover. Forty-eight ordinary and 25 special cases exercise opening flags. Twelve changed dependencies test refusal. These checks start inside the callback and do not certify the upstream detector.
5. A second CPU instance receives the observed ID, actor and translated synthetic pointers. The [native producer](queue.md) declines a full ring even though the linked callback marked the call. With a free slot, explicit publication, a synthetic ready source and one free voice, the stock dispatcher writes both expected gains and the 800-cent term. The resulting voice holds its own references.

## Repeat

From the checkout, set the [environment variables and inputs](../../../docs/development-environment.md) for a verified build. `$KitInputs` points to the prepared resource store. Run the following with the private configuration and title tree.

```powershell
& $Python312 -B knowledge-base/tools/sound_members.py --titles $Titles
& $Python312 -B knowledge-base/tools/sound_matrix.py --config $cfg --titles $Titles
& $Python312 -B knowledge-base/tools/cue_policy.py --config $cfg --linked $linked --kit-inputs $KitInputs
```

Keep any debug output private. Look at `AUF115` through `AUF121` and the [case directory](../../development/README.md). A reported missing cue calls for separate evidence of dispatch, available capacity, acceptance and final playback. No runtime patch is part of this study.
