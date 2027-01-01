# What a damage number stores

The [field records](findings.tsv) DRF020–DRF049 cover the private ARM layouts in v1.2.8. Use the three distinct record types even though two share a 32-byte size. All integers and floats use little-endian storage.

| Owner | Span | Read this first |
| --- | ---: | --- |
| Pending event | 32 bytes | Amount and zone at +0 and +4, style at +8, three source flags, contact at +12, XYZ at +16 and presence at +28 |
| Admitted label | 60 bytes | Event first, then birth, last shown stamp, anchor, top bias, side mask and visibility flags |
| Display layer | 5,644 bytes | 64 labels, active count, scan extent, 64 XY adjustments, obstacle count and 64 projected footprints |
| DigitWire frame | 2,072 bytes allocated | Six header words then up to 64 numbers. Copy only 24 + 32 × count bytes |
| Number | 32 bytes | Contact, amount, ink, center XY, scale XY and signed critical intensity |

The wire magic is `0x3147444D` and version is 4. The next words are generation, publication sequence, count and weight. Treat this as a shared in-process contract. The isolated layout function trusts earlier producers to prepare the header. Validate the entire input before adapting an external tool. An empty publication retires the last visible packet. A subsequent idle callback need not advance the sequence.

## Appearance

The linked producer test supplies each style with zones 44, 45 and 255, three sizes and six ages. Read the color as red in the low byte and alpha in the high byte. This table uses ordinary RGB order for a human reader.

| Style byte | Tint and size |
| --- | --- |
| 0, 10 | Ordinary or positive critical. White at 44 and unknown, gold at 45. The positive critical adds a pulse |
| 11 | Negative critical. Pink `#B58AFF` with a violet pulse. It retains the same zone-based size rule |
| 1, 4, 5–9 | Shell or phial, fixed and five elemental styles use `#FF8C32` |
| 2, 3 | Poison `#D08BFF` and blast `#70E85A`. See [the two settlement paths](../effects/status-labels.md) |
| 12 | Peer label `#83D6FF` |

Ordinary and critical labels use a factor of 1 below 45 or for the unknown zone, and 1.25 for an eligible large result. Apply the menu size divided by ten. The selector wraps between 6 and 18. The five weight positions from light to heavy map to stored indices 3, 1, 0, 2 and 4. A multi-unit step still moves by one position in that direction.

The positive or negative intensity falls to zero at 550 ms. Opacity stays full through 770 ms. The last 330 ms combine a 24-pixel rise with fading. Admission expires at 1,100 ms. [The replay](../../tools/digit_policy.py) tests the last tick and the first expired tick for two entries born 20 ms apart. The software screen callback has a [different time limit](software.md).

## Overlap

At first appearance, a shell or phial can avoid an ordinary or blast label. A blast label can avoid a shell or phial. The controlled two-digit overlap moved the second label 20.74 pixels in exactly three of 25 ordered pairs. The search tries right, left, up, farther right and farther left, subject to margins and occupied space. Later motion preserves the chosen displacement. This does not guarantee collision-free text in every crowd.

For a missing number, verify the queue limit of 128, layer limit of 64 and live prefix of the frame separately. A positive contribution can exceed the victim's remaining HP, as in [the short HP example](../projectiles/observer.md).
