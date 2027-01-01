# Charge Blade phial identity and Life admission

## Distinguishing the two phial families

The Japanese Charge Blade player class is constructor case 14 (`0xE`) with vtable `0x00E4F8F8`. In the weapon state, byte `+0x16C` separates the Element path (`1`) from the verified Impact path (other value). The bounded selector function at `0x00CA875C` chooses type-1C subtype 00 or 01 in mode 0 and subtype 02 or 03 in mode 1. Later observations confirmed that mode 0 covers ED-I/ED-II, and mode 1 covers AED. Mode and attack names must be corroborated at the source; a shared discharge-stage player field value E5 occurs in multiple moves. (LS010, LS013, LS014, LS061)

| Charge Blade family | Impact identity | Element identity | Final standalone v6 |
| --- | --- | --- | --- |
| ED-I | `1C/01` | `1C/00` | Positive active packets admitted |
| ED-II | `1C/01` | `1C/00` | Positive active packets admitted |
| AED | `1C/03` | `1C/02` | Positive active packets admitted |
| SAED phials | `3/ED` | `3/EE` | Positive active packets admitted |
| Counter after GP | `3/DE` | `3/E0` | Excluded |
| Element GP zero stage | — | `3/DF` | Excluded |

Type-3 objects have Japanese vtable `0x00E4CDD8`. Type-1C objects have Japanese vtable `0x00E4D8C8`. A previously proposed type-1C vtable `0x00E4CF28` was corrected by the constructor and AED event identity. Type and subtype are object bytes at `+0xFE/+0xFD`, and upper packed state bits outside those bytes vary across observations. Both Impact and Element have separately identified active and defensive families. (LS013, LS014, LS018, LS061)

## Creation is upstream of contact

The type `0x1C` constructor is at `0x00C6155C`. The ordinary mode selector is at `0x00CA875C`. A [separate caller](../discharge/choice.md) selects one delayed subtype at the 108 threshold. **Correction to LF086 and LF087.** The [factory and table comparison](../bursts/identity.md) places the delayed emitter on type `0x1C`. The earlier type `0x1B` identification used a different object. Its update does not have the same entry.

For subtypes 4 and 5 the table update branches to `0x00C60264` in JPN. Subtype 4 requests type 3 child `EE` and subtype 5 requests `ED`. A qualifying update reaches one call at `0x00C6051C` to `0x0064C730`. It decrements the remaining count at `+0x26E` after the request. The nearby search adjusts the location. [Timing controls](../bursts/emission.md) separate repeated calls from repeated emissions. This corrects the earlier interpretation of LS014 and LS070.

The number of phial contacts depends on loaded phials and target geometry. A first Impact SAED observation retained three zero-mask contacts. A later clean five-loaded-phial sample retained five ED contacts; some shared identical source/event instances. Both findings support the identity of observed contact records. Allocation counts, emission counts, contact counts, and final positive damage records differ. The sample does not establish a fixed five-phial cap or cover the possible sixth loaded phial. The [initialized schedule](../discharge/sequence.md) now covers a sixth request offline. A sixth contact remains unverified. (LS014, LS061, LS070)

Guard Point uses a separate one-shot trigger: `0x00CA88F0`, reached from the guard/collision path, sets state byte `+0x489` mask 2. The Charge Blade action consumes it, clears it and converges on type-3 creation at `0x00CA92A8`. That boundary creates an object, before its event table and later target contact are resolved. In the observed type-3 GP update, a table lookup with 40-byte stride supplies distinct records for DE, DF and E0. (LS015)

## Element Phial channels and defensive exclusion

The initial Element GP trace observed subtype DF, a zero integer, and no monster HP change. The static constructor data showed that physical and elemental channels are independently represented, so that observation alone could not rule out genuine Element damage elsewhere in the sequence. A later positive Thunder GP control identified subtype E0 with physical channel zero, elemental channel 14.3999996 and final integer 14. Repeated DF observations had final zero. These distinct packets explain how a zero GP stage and a real Element counterburst coexist. The Impact counterpart is subtype DE. The final v5/v6 policy rejects DE, DF and E0 from special admission. (LS015, LS016, LS018)

An Element SAED test with six storage slots found the positive sum equal to the observed monster HP loss, with zero-valued entries following. The fixed-size log could not establish the exact total or identify every overflowed entry. A later clean Thunder experiment captured seven immediate submissions. Two physical records had final values 98 and 85, and the five EE records were 32, 32, 64, 64 and 32. In all five EE entries the physical channel was zero and the elemental channel equaled the positive final integer. The total 407 matched the immediate monster HP loss. Differing hitzones can change the element result. Other elements and all geometries remain outside the specific Thunder sample. (LS017, LS070)

During an idle wait an eighth one-point target submission appeared. Later scene review revealed a flying small monster. The logger had filtered the target only, leaving that late contribution contaminated and unattributed. It supplies no evidence of an extra intrinsic SAED damage packet. The seven immediate controlled records remain intact. (LS060)

## Positive-admission controls under v5

The final classifier required active identities and positive signed damage. Cooldown-zero diagnostics established which packets could independently recover before the normal 12-unit production restriction was reintroduced. The logger compared each hunter-before value to the arithmetic expected after the previous accepted record. (LS019–LS025)

| Controlled action | Recorded damage values | Aggregate damage | Observed recovery |
| --- | --- | ---: | ---: |
| Thunder ED-I | 41 physical, 19 phial | 60 | 4 |
| Thunder ED-II, partial contacts | 30 preliminary, 48 physical, 19 phial | 97 | 6 |
| Thunder AED | 133 physical, three phials of 28 | 217 | 15 |
| Thunder SAED | 86, 85 physical; phials 32, 32, 64, 64, 32 | 395 | 26 |
| Impact ED-I | 13 physical, 13 phial | 26 | 2 |
| Impact AED | 121 physical, three phials of 27 | 202 | 15 |
| Impact SAED | 69, 68 physical; five phials of 71 | 492 | 35 |

In the partial Thunder ED-II control the operator confirmed that the first physical contact and its phial missed. The remaining type-1C/00 record directly supports admission. The prior Impact ED-II behavior-preserving test captured two distinct contacts in the same type-1C/01 family, independently supporting the shared identity. The Impact SAED accumulator order put the first ED record ahead of the two physical records. The record identities and sums still close, illustrating why presentation order cannot substitute for chronological submission/commit evidence. (LS020–LS025, LS061)

These diagnostic controls forced independent eligibility opportunities; production cooldown may reject a later packet within the same action. Combined physical/phial attacks can activate native Life through the physical branch even when their zero-mask phial source is excluded. A controlled splitter or per-packet capture is required to attribute the recovery to the phial itself. The final active-versus-defensive policy retains ordinary physical admission and distinguishes positive subtype ED/EE and 00–03 from GP and zero-damage packets. (LS012, LS019–LS025, LS061)
