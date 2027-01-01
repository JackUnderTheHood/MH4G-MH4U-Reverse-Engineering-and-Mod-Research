# Particle generator ownership, scale and age

## Owner, generator and compact transform

One attributed MHXX action supplied five linked generator headers in source row order. Every generator points to the common owner and the same relocated EFL payload. Compact transform indices were 0, 1, 2, 3, 2, giving four compact transform records of stride 0x130. G+0x12 carries the source row, G+0x14 points to its compact transform X, G+0x18 identifies the transform index, and G+0x30 points to its resolved model descriptor. The central bowl and cross actually share transform index 2. They still have different generated basis matrices (RS006).

The two central generators were observed after their first update with one active slot each and no free slots. G+0x20 points to the backing pool; +0xA8/+0xAC identify active head/tail; +0xB0/+0xB4 are free head/tail. The low half of +0xC8 was 1. The high half of +0xCC held the slot stride, 0x140. G+0x190 is a cumulative successful initialization counter, independently tied to the increment at MHXX 0x005D5EC0. A count of one at this stop cannot be generalized to all possible generator and active instance states (RS006).

The recorded owner had eight unit opacity factors at +0x180 through +0x19C, a unit axis triple at +0x1A0 and a scalar of 1 at +0x1B0. Compact X could already hold scale 0.25 and a common translation. This rules out treating constructor scale, generator scalar and effective render extent as interchangeable.

## Authored update inputs

These model scalars and vector recurrence inputs are from the original MHXX resource and are shown as initial value, increment and damping. Counts refer to ordinary update visits, conditional on admission and absence of external removal.

| Source | Scalar | Initial vector | Vector increment | Vector damping | Attack / hold / fade |
| ---: | --- | --- | --- | --- | --- |
| 0 | 9, -0.1, 0.9 | (10,10,6.2) | (0,0,0.1) | (0.9,0.9,1) | 0 / 0 / 20 |
| 1 | 6, 0.1, 1 | (15,15,-6.1) | (0,0,0) | (0.95,0.95,0.95) | 0 / 0 / 7 |
| 2 | 10, 0.1, 1 | (6,1,6) | (0,0,0) | (1,1,1) | 0 / 0 / 10 |
| 3 | 3, 0, 1 | (22,30,2) | (-1,-5,0) | (1.2,1,1) | 0 / 7 / 0 |
| 4 | 10, -2, 0.7 | (16,16,10) | (0,0,0) | (1,1,1) | 0 / 10 / 0 |

The negative vector components and zero crossings can change projected silhouette without slot retirement. A particle's envelope counter is an engine update quantity. Conversion to seconds requires independent time/cadence evidence (RS005).

The native scale calculation at MHXX 0x005C3DF0 forms a scalar O+0x1B0 × G+0xF0 and multiplies the owner's axis triple by that scalar. If the X+0x10C mode nibble is zero it also multiplies the axis triple by X+0xE0 and the scalar separately by X+0xFC. It stores the scalar at G+0xF4 and the triple at G+0x138. A synthetic example with dissimilar owner, axis and X factors distinguishes these paths. Multiplying the extra X scalar into the triple would yield the wrong result. The child-producing path also copies both parent scale components and may update the scalar later. Native property names mParticleScale and mParticle3DScale support the distinction. Actual effective factors require an attributed instance and draw; those statically named properties alone do not establish the target writer (RS008).

## Envelope first update and removal

The ring envelope tail was located from generator backing pool, per-generator motion offset and descriptor stride multiplied by the instance ordinal. The direct ring sample recorded scalar 0.8099999428, fade count 10, remaining count 9 and phase 3. Its squared fade agrees bit for bit with (9/10)² in binary32. The cross sample recorded scalar 1, hold count 10, remaining count 9 and phase 2. Physical color endpoints at I+0xF0 and +0xF4 are interpolated with current selector flags and Q. On the captured ring, floor(0.81 × 256) = 207 and (128 × 207) >> 8 = 103. Thus the newly stored ring endpoint has alpha 103 while the older endpoint has alpha 128; selection Q = 0 can still submit the older endpoint. The capture establishes the source scalar color update independently from final draw alpha (RS007).

The ordinary envelope native helper 0x0052885C has two distinct exits. In fade phase, the remaining counter reaches zero, scalar becomes zero, a local removal bit is set, and the helper returns false. Its caller 0x005CFDEC calls removal 0x005C12B0 before later color and scale writes. The final rendered sample must not be fabricated by appending a surviving zero-alpha endpoint. In hold phase with no third segment, the transition to phase 4 can return true once; removal takes place on its following terminal visit. Consequently the cross/flare can persist for an extra visit after authored hold, under unchanged gates. The original slot evidence does not establish when the resource is destroyed, when GPU usage finishes or when reuse is safe.

A later V825 admitted 50 archived draws spanning all five source roles. The 33 fading records met the authored counts 20, 7 and 10 bit for bit; 17 held records retained scalar 1 under the corresponding conditions. All 50 newest endpoint alphas matched the recorded base coefficient and envelope. Compatible Q ranges were inferred from draw submission; Q itself was not captured in that particular archive. This supports preserving age-specific interpolation while changing authored base colors. It does not align individual MH4G update ages to the MHXX media clock (RS025).

## Generations and repeat failures

An early lifecycle implementation used one immutable first-action recording generation for sustained render correction. The live action counter advanced with each new owner, so the first action admitted correction and later independent openings failed that test. V824 separated the first-action recorder identity from the active runtime correction generation. It invalidated pending runtime identity before reset, published the new action identity before accepting corrections, and retained immutable first-action counters in the recorder. A negative mutant restoring the old comparison failed on the second action. The production saver retained first-record contents across later action changes. Address reuse required the new generation, rather than equality of an old allocation pointer. The runtime effect could subsequently initialize across repeated openings without requiring the diagnostic recorder to reopen (RS024, RS047).

A second family of failures involved command attribution. Initial five-row CPU claims did not prove a later GPU terminal. V065's one-shot ScopeClose observer only inspected row 0 due to the inherited single-record gate; its absence of rows 1 through 4 was a collection defect. Correcting the observer required generation, thread, context and whole command content identity at each boundary. See [integration](integration.md).
