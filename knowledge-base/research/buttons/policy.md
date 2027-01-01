# What can discard a snapshot

Read `J12-19416` and `J12-19504` together. The full refresh and the later flush differ in both timing and bytes affected.

- After the history copy a failed eligibility check returns before sampling.
- A positive work timer at `+0x13C` can clear all 196 bytes starting at body `+0x3A0` and return.
- An admitted pause path clears the same span but copies selected directional halfwords back and continues. In particular, the button words can be zero while directions are present.
- `J12-19504` can clear the first 24 bytes, pending fields, hold states and durations. Some service cases retain timer six. A separate manager condition can also clear one stick strength.
- Late restrictions after the button decoder can remove selected command bits. Inspect the result on both sides of the outer branch.

## Regional manager control

| Predicate input | JPN | USA and EUR |
| --- | --- | --- |
| Session code | `+0xAD4C` | `+0xAD50` |
| Signed state | `+0xAD20` | `+0xAD20` |
| Bit 30 | `+0xAD60` | `+0xAD64` |

The branch at `J12-13825` accepts code 100 only for signed states 8, 13 or 18. For code 1450 it requires bit 30 and a signed state above 19. The byte 255 represents −1 and fails. The probe puts a contradictory code and bit at the other region's positions. This is another reader of the [manager fields](../hunters/gauges.md). Do not transplant the same predicate to unrelated features.

## Short releases

For the ordinary mask-eight route a hold longer than 16 selects two flags. A released button with a positive duration through 16 produces the short request. In the alternate route a second window can start at 12. A second edge and an expired wait use different comparisons with option 18. The fixture controls that route predicate and separately tests a present, allowed actor in the same area. The option readers reject indices of 32 and above. Invalid reads yielding zero do not imply a successful equality test against zero.
