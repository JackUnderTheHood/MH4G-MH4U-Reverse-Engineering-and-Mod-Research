# Charged Double Slash GP

## Selecting the protected phase

The requested mechanic guards during the held charge in sword mode while the hunter has the shield in front, and must permit the charged attack to follow a successful light or medium block. The first RC1 mistakenly targeted the moderately charged release, `00220400`. A no-contact probe reached that action and expanded the mask, but an attack during the actual hold still got through. The operator confirmed the desired protection was earlier, while the input remained held. (GS001, GS008, GS041)

Three charge-duration observations located a shared held Action `00340400` before the release choices. Moderately timed release used `00220400`. The short and automatic release samples used `00330400`. The later entry audit also identified release `00360400` outside the charge-hold classifier. The initial combined IPS protects the standing-charge entry. It establishes F0 by augmenting a native request of 2 at F0 of 1, using the same setter and filters as fast v4. The change to target the actual hold in RC2 produced a positive guard contact. (GS014, GS041, GS042)

## Handling the result at the actual transition

The result grades have the following meaning for the target charge hold.

| Native result | Continuation policy | Non-red result | Red result |
| --- | --- | --- | --- |
| Group 5, substate 3 (small recoil) | Keep charging | Guard, no burst | Guard, native burst |
| Group 5, substate 4 (medium recoil) | Keep charging | Guard, no burst | Guard, one native burst |
| Group 5, substate 5 (large recoil) | Allow native transition and interruption | Guard, no burst | Guard, one native burst |

The initial result hook at the later writer `00B05538` would encounter an action-state structure already being reset. The final charge handler instead intercepts the entry `00B05488`. At entry it can inspect the actual player and incoming result arguments before native state clearing and the two packed Action writes. For admitted substate 3 or 4 it returns through the original caller's expected convention, suppressing the full action transition. For admitted substate 5 it forwards through the original entry. Other Actions and results follow the original path. (GS001, GS017)

The RC5 attempt copied the fast burst policy by setting the pending byte mask. Observations found that the charge could successfully continue yet leave that request outstanding, so the test separated continuation from the natural fast burst consumer. RC6 retained the earlier recoil rules but switched to calling the regional native `CA92A8` equivalent directly when the actual player, old standing-charge Action, group 5, permitted substate and red-shield timer pass the gate. The documented ABI saves the old call state, recovers the incoming result after the native call, and preserves condition flags and the path's live registers. The result can safely continue or interrupt according to the original result grade. (GS001, GS008, GS017)

The three-recoil × two-shield-state test matrix above passed in the original combined emulator release for all three checked regions. Release durations, both fast branches and primary follow-ups also passed. The JPN RC6 record explicitly counts one burst in the medium- and large-recoil trials and confirms a burst in the small-recoil trial without an exact count. The release summary reports single bursts in its tested outcomes. Repeated multi-hit attacks remain without a dedicated matrix. In a separate attached-debugger quest-exit session, a trap followed by segmentation faults invalidated that process. Large recoil was subsequently tested after fresh quest loading, leaving the attached-debugger exit condition open. (GS014, GS043, GS058, GS059)

## Combined v1 and later entry expansion

The fast v4 and charge RC6 components originally claimed the same mask helper and most of the same executable tail space. Their independently installed overlays conflicted. The Combined v1 implementation merged the Action dispatcher across neutral fast, directional fast and standing charge, retained the fast-contact request branch, and added the charge result-entry branch. It uses one 792-byte cave and three hooks. Standalone fast v4 and Combined v1 are mutually exclusive packages. (GS015, GS016, GS042)

The November 17 JPN 3GX v0.0.13 comparison resolved a separate coverage gap. A sword attack followed by hold selected `000A0400 / motion 056A`; a standing hold selected `00340400`. Both entered the shared stage-zero setter through native `00CA3C08`, with the respective calls `00CA3F1C` and `00CA50D0` into `00B0B4CC`, and requested mask 2 at `00B0B538` with before-F0 equal to 1. The standing branch obtained `0x2013`, but the chained branch obtained only 3 because the whitelist omitted it. The held states both cleared before shared release `00220400`. The observation establishes an omitted mechanical window; the missing ring and cue were corroborating presentation observations. A subsequent v0.0.14 added the chained entry and the player reported a ring and red-shield burst. V0.0.15 also extended the small/medium result continuation gate. Full gameplay grades for the new path were still due. (GS001, GS044)

A later native transition scan also found two additional held-charge Action families. The first sword slash `04/0567` leads to `0A` from row `0102BE68`. The second sword slash family `02/18/1E/2B` with motion `0568` leads to `35` from rows `0102BCF2` or `0102C93C`. The stock roundslash family `0D/12/25/39/3A/3D/40/4C` and related `0578` family `41/42/43/48/49` feed `38` via `0102CA44`, `0102CB4C`, `0102CC96`, `0102CD9E`. At native W14 dispatcher `00CA7FC8`, each of the four charge-hold Actions selects its own small discriminator for `00CAA958`; the rows at `0102B534/554/574/594` all converge on `056A`, and phase zero reaches the same native mask helper via `00CAA9D8`. Thus there are four relevant entries.

| Held entry | Later shared-policy membership |
| --- | --- |
| `00340400` | Standstill |
| `000A0400` | After first sword slash |
| `00350400` | After second-slash family |
| `00380400` | After roundslash-related family |

Offline tests of v0.0.36 and v0.0.40 showed that the first and second rows of this table were admitted while the third and fourth were passed through. The test exercised 32 cases per build (four Actions × four settings × two initial masks), plus four prepared transitions. All four transitions reset; the allowlist was incomplete. The later v0.0.45 shared-policy source admits all four held Actions and excludes release Actions `00220400`, `00330400` and `00360400`. The result policy additionally checks an active `0x2010` window for non-standstill charge entries to distinguish contact from other reasons to invoke the native setter. (GS044)

The later shared plugin aligns the mechanics and presentation classifiers while separating their enable bits. Fast GP is policy mask `0x01`, charge GP is `0x02` and presentation is `0x04`. A published charge-opening sequence carries player, Action and state ownership. It informs ring/cue timing, and is additional to the actual native contact and phial result. The August v1 IPS has the narrower standing-charge scope; later source and replays do not retroactively change it. The charged entries identified from JPN dispatch do not by themselves establish identical new coverage on USA/EUR or on hardware. (GS042, GS044)
