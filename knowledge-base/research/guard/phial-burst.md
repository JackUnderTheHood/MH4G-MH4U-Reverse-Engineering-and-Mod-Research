# Red-shield phial burst, hitboxes and damage

## Contact and request consumption

In the established JPN v1.2 path, the native contact routine `00CA895C` invokes the byte-mask setter `00B10EFC` with mask 2. The state byte at `player+A29C`'s `+489` gains that mask. A tester compared identical inline arithmetic and flags with the final byte store enabled or suppressed. The positive trial produced the ordinary accepted GP and burst, three suppressed-store trials retained GP but lost the burst, and restoration recovered the burst. Small and medium recoil were seen while the store was suppressed. (GS028, GS029)

`00B3791C` calls `00B1D5EC` to test the mask, conditionally clears it using `00B0E430` and transfers to `00CA92A8` at `00B37940`. Skipping this last call kept the existing test and clear behavior. More than ten reported accepted GPs in the suppressed variant lacked visible bursts. Restoration produced six accepted GPs and six visible bursts across medium and small recoil. This was causal evidence for the burst execution path independently of guard results. (GS030)

The final fast v4 adds the request at the earlier successful result writer `00B05538`. It identifies the target context, checks old Action `000B0400` or `001C0400`, result group 5 and substate 3–5, and tests the true player's red-shield timer at `state+60`. The final charge implementation uses the same native burst function directly at its separate result-entry hook. The charge's continued hold can prevent timely consumption of the queued mask, so a direct submission after the same eligibility checks avoids the pending request. (GS015, GS017)

## Effect object and registered attack

`00CA92A8` determines the burst effect family `DE` through `E4`, computes a position using the player's position and facing, and calls `0064C730`. The created type-3 object includes both a graphical effect node at `+29C` and a native collision record at `+168`. The object has generated attack-property values at `+2A0`, `+2A4` and `+2AC` that are propagated to its downstream collision payload. Earlier analysis restricted the visible-node subpath to presentation. The later closure of the collision path showed that the complete object also carries an attack. (GS030, GS031, GS032)

| Type-3 field | Same field within embedded record | Observed meaning |
| --- | --- | --- |
| `+1A8` | `+40` | Primary attack/result flags |
| `+1AC` | `+44` | Secondary modifiers |
| `+1B0` | `+48` | Numeric strength/value, read as signed halfword during entity hit processing |

The common constructor `00992CE4` supplies the embedded collision record to `00B58DC8` with a type, owner and native attack record. The general constructor copies attack parameters into the primary and secondary flags and the numeric payload. Its support for multiple attack sources explained why earlier searches of common hitbox construction did not isolate a unique GP-specific producer. A cross-build sequence with the same three offsets at JPN `00BD4EA0` and USA `00BEEEC8` was also excluded because its actual base belonged to an unrelated attachment transform structure. (GS031, GS032)

## Collision registration and pairing

The type-3 update path supplies `object+168` to `00B58DB4`, which calls `00BD364C` using the global collision manager at `00F97AF4`. The native insertion function requires nonzero record byte `+5` and a shape pointer at `+80`. It prepends the record to manager head `+2028`, storing the previous head in record `+2C`. Its neighboring function `00BD3674` uses `+3C` shape data and manager head `+202C`. `00BDB0B4` initializes both heads and publishes the manager. (GS033)

The large update routine `00BDA990` walks the first and second lists, filtering record identity, type, masks, owner and status. `00BD37B4` takes the active record's shape at `+80` and receiving record's shape at `+3C`, selects among nine pairings of three geometry classes, records the accepted result at byte `+6` of the receiving record and writes the contact point at `+20/+24/+28`. This resolves record-to-record contact. `00BD42B4` handles the active record versus entity collision data obtained via the entity's `+E28` pointer and its `+574` field. Its nine geometry combinations converge on `00BCFBEC` at successful hit site `00BD49DC`. These establish the native hitbox processing branches; particular shapes, damage volumes and visual extent must be measured separately. (GS033, GS034)

## Result accumulation to current HP

At `00BCFBEC`, the active record and entity remain separately identified. Processing uses `record+40/+44` as independent attack-property flags. `record+48` is read as a signed integer, converted to float and used in result calculations that also depend on `00BD6BA4`. The ordinary action-classifier consumer in this function was an earlier false lead. Its relevant generic floating-point replacement does not establish burst-specific behavior. The real numeric channels are submitted to `00919D0C` with entity, part ID, channel, computed primary value and additional mode/value parameters. (GS034, GS035, GS057)

The entity accumulator at `state+4B0` receives scaled per-part and per-channel values. The partition selector `0091D5FC` obtains a part descriptor and returns partition 0, 1 or -1. The scaling helper `009157C4` applies entity-dependent multipliers and bounds positive results to at least 1. Channels 0–10 use partition-relative signed-halfword slots from `state+4B0 + partition*10 + property*2 +14` (all offsets hexadecimal). Channels 11–15 use global halfword slots and 16–18 include additional specialized result handling. Adjacent state slots `+4F8` and `+4FA` receive specialized accumulations from `00925D5C` and `00925DD0`, including source and mode tracking. (GS035, GS036)

`00909930` consumes eight signed-halfword per-part values starting at `state+4B4`. It sums the accepted results while also updating remaining part and reaction values. At `0090A26C` it passes the negative aggregate and maximum HP to `00925128`. The final function writes current HP at entity-state `+3E8`, clamps it to zero or the supplied positive upper bound, and applies a protected minimum derived from normal maximum HP `+3EC` and the ratio at `+3F8`. This closes a static path from burst registration to the native HP sink. The earlier visual PASS/SKIP experiments establish the visible burst dependence, while this code analysis establishes how a qualifying collision produces the native damage result. An actual per-hit HP delta or every phial-type damage formula would require a separate measurement. (GS037, GS038)

## Correlation and corrections

Red versus non-red ordinary-GP event-slot comparison originally isolated three short-lived event records. Later suppression of the relevant kind-3 event producer alone left seven of seven observed bursts, and suppression of all three correlated creation calls left four of four. The type-3 burst object does submit a related event through `00C39E48` and `0030D328`, but the suppressed retained-event calls were unnecessary for the observed visible burst. It was a parallel feedback branch. Two real red-shield contact trials also recorded zero calls on either of the two proposed native `00CA9154` edges after an earlier no-contact smoke, excluding those edges as required in the tested fast-GP path. These negative results are kept because a related event or possible callback is insufficient evidence for the causal attack route. (GS001, GS039, GS040)
