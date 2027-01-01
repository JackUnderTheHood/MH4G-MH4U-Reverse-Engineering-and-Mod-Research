# Video evidence, time and visual comparisons

## Original source recording

The first target reference was an MHXX Guild no-contact Fast Morph recording reported at 50% simulation. The original 1,920 × 1,080 H.264 stream had time base 1/60000 and nominal 60 recorded frames per second. The source presentation timestamps, not decoded frame numbers or later crop timing, govern temporal observations. An earlier 25-fps crop dropped 21 original samples and was rejected as an evidence source.

| Visible event | Source-media PTS |
| --- | --- |
| Last absent | 0.627333 s |
| First identifiable glow | 0.644000 s |
| Clipped peak plateau | 0.660667–0.710667 s |
| Expanded ring | 0.760667 s |
| Rim fades toward central star/haze | 0.860667 s |
| Last visible | 0.977333 s |
| First absent | 0.994000 s |

The first and last visible samples are 0.333333 s apart. The two adjacent absent samples are 0.366667 s apart (0.994000 minus 0.627333). Onset and disappearance lie between these samples. The earlier 0.350000 s upper bound missed one interval. Saturation prevents selecting a unique brightest frame or recovering original RGB and opacity. Apparent screen-space extent is not a native shape radius. If the game advanced at a stable 50% rate throughout the recording, those bounds would correspond to about 0.166667 to 0.183333 s of game time. The video alone cannot verify the rate. A composite may begin from the shield/actor region and continue independently from the exact GP state window (RS037).

The mixed AAC audio rose above twice its pre-event RMS at 1.030000 s and three times at 1.110000 s. The measured onset of that elevated mixture is 0.386 s after the first visible ring, but it does not isolate the identified native sample and cannot establish actual GP audio delay, exact peak or time-stretch. Native tied sound evidence and independent operator listening are studied in [audio](audio.md).

## Four-activation V827 recording

A later 50%-reported recording submitted for V827 review contained four clear visible GP composites whose first conspicuous source timestamps were 0.866667, 6.616667, 11.900000 and 20.950000 s. Every sixth decoded frame was first scanned for the complete clip, then dense adjacent windows and selected full frames were rechecked by source timestamps and checksums. In the first three the camera viewed the action roughly from the side. The fourth was more overhead/oblique. With that view, the light patches made an oblique chord while the bright cross appeared nearer horizontal/vertical.

In the second event, one selected patch chord measured approximately 6.3 degrees from vertical with a broad heuristic range around −2 to +16. In the fourth, another light chord measured approximately 13 degrees from horizontal with range about +2 to +28. The selected patches need not be corresponding physical points on a single layer, and the cross center clips. These are screen references without world normals, surface identity or signed convexity. The user separately reported V827 alignment on flat ground, mismatch on slopes and native MHXX alignment on slopes. Those gameplay observations supplied the motivation for pose investigation. They do not create a registered matching slope video (RS038).

The causal hypotheses were distinct. Camera-facing highlights and inherited body geometry predict different projections when the view moves. Ground-dependent owner inclination predicts a relation under equal camera and actor heading with independently identified slope. Birth-frozen versus later-update behavior predicts an age-dependent difference. Saturation and changing alpha can reveal different rim bands. A decisive test needs corresponding points or native transforms and controlled pose/phase. The independently measured CPU owner inclination is not numerically interchangeable with any annotated screen chord.

## Frontal brightness and timing comparisons

Later reports used resampled 400 × 240 window images or native retained LCD outputs, with fixed regions around the projected GP. Threshold counts commonly used encoded Y ≥ 240 and at least +32 over a quiet reference. Rim coverage uses multiple radial rays with a requirement for consecutive qualifying samples. Those paired-reference counts differ from absolute Y ≥ 240 counts used in the scene-filter study. Native presentation cadence may repeat screen images. Some recordings include overhead from unrelated diagnostic collection, and later high-intensity flash may belong to ordinary weapon animation. At least one earlier bright window peak was camera movement with a menu open; source action phase and present-source identity were checked in a new capture to correct the association (RS043, RS055, RS056, RS047).

Same-input GPU replay and separately archived window clips answer different questions. The former can isolate particular register/texture/opacity operations in a controlled input and verify exact attachment bytes. The latter can establish user-visible appearance and comparative phase behavior under actual emulator conditions. Independent render scale, pose, scene correction, bloom, area filtering, capture quantization, anti-aliasing and display filtering can alter visible width. Only the isolated mechanisms explored in [presentation](presentation.md) have measured stage attribution. No full video-to-CPU-action-generation join or physical-hardware video equivalence is implied.
