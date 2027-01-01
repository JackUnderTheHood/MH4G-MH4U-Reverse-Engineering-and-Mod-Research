# Hit-record identity, hitzone and damage source recognition

## Native event fields

The contact resolver at `0x00BCFBEC` saves the victim in the event at `+0x90` and the contact flag at `+0x94`. The three stores at `0x00BCFD7C`, `0x00BCFD88` and `0x00BCFD94` copy the hit XYZ immediately before the load at `0x00BCFD98`. The 3GX observes this interior latch and joins it with the later contribution at `0x0090B7E4`. Source selectors and stored actors are required for source-specific admission. [DS010–DS012, DS013]

| Hit-record field | Storage and observed use |
| --- | --- |
| `+0x0C`, `+0x68` | Emitter/owner references; semantics conditional on selectors |
| `+0x10`, `+0x67` | Record/emitter selector and owner selector, respectively, byte-sized |
| `+0x20`, `+0x24`, `+0x28` | Three 32-bit position components |
| `+0x30` | Physical/shot flags, 32-bit |
| `+0x34` | Native ID, 16-bit, part of qualified association |
| `+0x38` | Signed halfword physical power on the ordinary setup path |
| `+0x3C`, `+0x40` | Attack flags and elemental flags, 32-bit |
| `+0x4C` | Critical appearance byte; 2 positive and 1 negative under verified resolver guards |
| `+0x66` | Source mode/discriminator byte |
| `+0x7C` | Origin marker byte in qualified projectile routes |
| `+0x90`, `+0x94` | Target pointer and byte latch (1 required) |

At the native resolver body frame, `SP+0x48` retains the selector and `SP+0x54` the chosen attacking actor. The verified P7 ledger callback reads the caller return, signed positive amount and ordinary slot, requires `r0 == r5 + 2*slot`, and consumes the associated record exactly once. It checks that the latched victim, live victim state, caller, source identity and copied position agree. An eight-entry contact key set keys on resolver-stack identity and is invalidated by a new invocation using that stack or a capture toggle. A missing match cannot supply a valid contact point. An ordinary positive hunter amount can still enter the queue without a point. See the [paired controls](../projectiles/observer.md). These are implementation conditions, with linked fixture acceptance for the tested shapes. [DS010, DS013, DS014]

The early source classification used discriminator 1 for player-manager routing (manager pointer slot `0x00F98F08`), 2 for large-monster routing (`0x00F12214`), 4 for unresolved mode 2 and other values for unresolved mode 3. The later companion and carrier work identified overlapping native discriminators: the field alone cannot universally identify a hunter, companion or monster. Keep the record/owner selectors distinct from the four accumulator modes. [DS003, DS005, DS013, DS015, DS016]

## Hitzones, affinity and palette

The native row selection call at `0x00BCFE30` is followed by a frame-local pointer store at `0x00BCFE34`. The P7 adapter reads the same row at producer `SP+0x64` and the selected physical channel at `SP+0x94`. In the scoped native branch `0x00BD411C` and `0x00BD4120` load cut and impact columns 0 and 1; `0x00BD085C` reads column 2 for shots. Elemental selectors correspond to flags `0x10`, `0x20`, `0x200`, `0x40`, `0x80`, and columns 3, 4, 5, 6 and 7. The element path excludes mask `0x20208000` and only accepts a recognized selected element. Unknown rows, channel mismatches or byte values over 100 use unknown 255 in the adapter. [DS008, DS010–DS012]

The physical route's two critical-marker stores at `0x00BD1224` and `0x00BD12F0` write record `+0x4C`. The actual stock physical multipliers 1.25 and 0.75 are guarded alongside the code that sets 2 and 1. The tested appearance rule assigns gold for known hitzones of 45 or higher, white below 45 or unknown, with separate critical accent and negative-critical lavender. The prior captured contribution 39 and ledger slot 0 carried no qualified hitzone information. [DS008, DS010, DS053]

The maintained December 26 ranged feedback revision revisited mixed shot flags. An ordinary shot selects column 2. With mixed `0x21`, select it only if both higher-priority bits are clear, native type differs from 1 and 4, and the caller permits shots. Physical selection retains cut/impact behavior. A known value 45–100 uses yellow for ordinary and positive critical damage. Six maintained region/platform paths plus three regional previews passed 840 channel cases and 120 color cases per path, including conflicting columns, special types, restricted callers, and values 44/45/49/50/100/101/255. A saved Japanese Zamtrios observation identified three hitzone-45 contacts with displayed damage 21 and packed RGB `0x00D7FF` confirmed yellow by the operator; a separate hitzone-30 contact had damage 14 and white CPU color. Attack flags were not sampled in that field trace, so the mixed-case correction derives from the model. [DS024]

## Phials and shells

The preserved P7 classifier inspects the final emitter vtable and packed identity at emitter `+0xFC`. Source type occupies the byte at `+0xFE`, subtype the byte at `+0xFD`. Admission remains tied to the positive stock contribution. The following associations describe precisely the examined classifier and native guard context. [DS010–DS012]

| Family, JPN vtable | Identity | P7 style selection |
| --- | --- | --- |
| Immediate Charge Blade phial, `0x00E4D8C8` | Type `0x1C`, subtype 0–5 | Even subtype elemental, odd subtype impact. AED: 2/3. |
| Burst explosion phial, `0x00E4CDD8` | Type 3, subtypes `DE` and `ED` | Impact phial |
| Same burst emitter | Type 3, `DF`–`E4` and `EE` | Elemental phial |
| Gunlance shell, `0x00E4D158` | Type `0x0B`, subtype 0–6 | Shell |

The elemental phial style can inspect the element channel from the same row. The shell/phial palette is orange, with separately classified effects and critical states for the ordinary weapon paths. This is an enumerated final-emitter matrix, not a claim that every named move or secondary explosion in every region has been observed. Unknown subtypes remain outside these classifications. A reported earlier phial-healing observation was withdrawn and cannot support a bug or fix claim. [DS010, DS051]

## Companion and projectile ownership

Direct `uOtomo` builder `0x00967440` supplies mode 4 and record/owner selector 3. The direct actor vtable is `0x00E4AE04`; the manager pointer slot is `0x00F98E4C`, with manager vtable `0x00E45438`. `0x00683E0C` retrieves the two companion slots at manager `+0x24/+0x28`; the initializer at `0x00683B5C` records slot and hunter index at cat state `+0x25/+0x24`. The player manager table is at `[0x00F98F08]+0xA98+4*index`; local ownership is checked against `[0x0106C3F4]`. Carrier wrapper `0x00994818` writes owner `+0x134` and owner type `+0x138`; the embedded hit record sits at carrier `+0x168`. [DS015]

The original r24 modeled projectile shapes associated three emitter windows `0x00C3E5EC`, `0x00C429D4` and `0x00C5BA68` with classes 004/006/022. The r25 recheck corrected those class associations to `uShell005`, `uShell007` and `uShell023` from the native vtables. The original modeled shape admissions remain meaningful; the originally assigned class names are withdrawn. The r25 operator report noted visible ordinary Palico numbers, apparently missing bomb numbers and uncertain weak-point color. Saved r24 diagnostics counted 10 Palico admissions and seven first projected draws, without per-bomb identity. [DS015, DS016]

The r25 bomb study identified an actual type-3 child spawned by the type-6 throwing route via `0x0064B07C`, with inherited-owner copies at `0x00C41D1C` and `0x00C41FCC`. A direct cat-owned child can come from `0x0064C6B4`. Child initializer `0x00C393D0` builds the attack record at child `+0x168`; mode comes from subtype table `0x00FFE7F4`. Two categories were accepted in the linked r25 fixtures:

| Form | Subtypes | Qualifying ownership |
| --- | --- | --- |
| Inherited throwing child | `00`, `01`, `02`, `0C`, `0D`, `10` | Mode 8, owner selector 2, origin 3; child owner field, retained parent marker `+0x139`, carrier comparison byte `+0x130` |
| Direct Palico child | `27`, `2F`, `30`, `31`, `32`, `4A` | Mode 4, owner selector 3, origin 3, same typed local cat in shell and event |

Child `+0x134` can be cleared when the parent retires. It is not a permanently valid parent pointer. Mode and emitter shape cannot replace the independent ownership check. The r25 fixture rejected a mismatched comparison byte, changed origin, stale/missing contact and zero native amount. Physical cut/impact 44/45 controls and twelve modeled bomb cases passed. Named moves, further classes, team effects and network ownership require broader qualification. [DS016]

## Hunter barrels and siege objects

The r24/r25 history initially refused ordinary barrel explosions at source admission. Small barrel IDs `4D/4E`, large `4F/50`, supply `30B` and bounce `51/52` begin as uShell006 placement objects, then uShell003 children. The original item handlers at `0x00B2C850` and `0x00B10F14` call launcher `0x0064C7F4`. Ordinary child records use mode 8 and origin 0, including owner selector 2. JUMP `54` and anti-dragon `310` take distinct direct-owner mode-1 child paths, subtypes `0F` and `0E`, and were already admitted. The twelve stock/hooked checks supplied a pre-ledger amount 37 and measured adjusted 27, native slot 17→44. Only the two special mode-1 cases queued in those early versions. [DS017]

Later P7 source contains qualified mode-8 hunter barrel and siege branches. The siege family uses vtable `0x00E4D628`, type `0x16`, embedded record, `+0x3C == 0x2001` and positive halfword power. Native owner and parent-owner bytes, event origin and live hunter identity must match. A separate condition admits stage-dispatched subtype 8/9 records without a player actor when owner type 3, parent 3, origin 2, owner selector 2 and event owner equal the shell. The Great Desert exception reads the session pointer through the JPN slot `0x00F976B8`, stage `+0xC8C` and area `+0xC90`. It checks the emitter byte `+0x130`, target vtable `0x00E47C08` and target model 46. [DS010, DS020]

Earlier notes called both area inputs shooter indices. The [native start and launch paths](../projectiles/area.md) separate the two meanings. In v1.2.8 the [special fallback](../projectiles/fallback.md) still uses the area as a roster index. Preserve that distinction when checking the released behavior. The inherited Palico fixture establishes a comparison, with the source of its own byte still to be followed.

## Poison and Blast

Poison has separate HP and visual timers. Native active bit 0x02 at state `+0x7E80` is set and cleared by `0x0090D520`/`0x0090D468`. `0x00925458` clears staged amount `+0x7A6E`, advances timer `+0x7970`, and stages the parameter amount at `0x009254FC` when the elapsed/period quotient changes. The status commit call at `0x0090A224` reaches the HP helper and may receive a 1-HP correction through `0x0090A24C`; the merge is at `0x0090A250`. Bubble request uses another countdown at state `+0x791C`, reset to 90 units and request `0x03EA` at the visual path `0x0092EB98` → `0x00925EA4` → `0x003862C8`. A bubble can occur without an HP tick. [DS018, DS019]

Requested poison effect resolves an MEF v9 row and a joint selector/local XYZ, using a model joint getter via virtual slot `+0x54` and the matrix remap. The scoped JPN ordinary getter is `0x00CE51C4`. The model stores the bank pointer at `+0x224` and the remap pointer at `+0x228`. The adapter checks the 256-entry limit, allocated count and stride `0xA8`. It copies XYZ and checks the identities again. Joint and geometry fields can differ by monster and revision. The tested example em011 resource has amount 8 and period 120; this is a specific resource value. [DS018, DS019]

The P7 status adapter observes poison call `0x0090A224`, death decision `0x0090A3B0`, continuation `0x0090A3C4` and the separate Blast settlement window at `0x00901180`. Poison candidate value is the qualified same-target positive HP drop across its local commit, while Blast uses its distinct settlement and attachment validation. The normal reaction tail remains relevant to full HP outcomes. These sources retain their pink-purple and green styles. [DS019, DS021, DS051]

## Monster contacts and multiplayer limits

Stock P3 added direct and carrier monster recognition to the existing two callbacks. Direct native constructor `0x0091CB08`–`0x0091CB20` produces selector 1 and mode 2, with the same actor in the object and owner fields. Carrier builder `0x00992D38`–`0x00992D98` instead uses selector 2, mode 2 and owner selector 1, checked against carrier owner pointer/type at `+0x134/+0x138`. The attacker and victim must be distinct, their live state objects must agree with the resolver frame, and each positive max HP at state `+0x3EC` must be plausible. The native resolver examines both state `+0x1B4` bit 0 values and scaling rows. P3 does not recalculate the native amount. [DS013, DS014]

The private packet stays 24 bytes. A previously unused private bit combination maps to public style 12, light blue `#83D6FF`. The 32-byte public event is preserved. Sixteen direct/carrier and scaling combinations, 25 refused cases and a three-item equal-value batch passed, with no duplicate output from a repeated ledger callback without a new contact. The CPU renderer replay checked two bursts and the original 122 older source cases. These are modeled pairs. Historical monster-to-monster HP data strengthen source recognition for those sampled pairs without proving general online behavior. [DS013, DS014, DS057]

The reviewed records do not establish individual remote hunter identity, authoritative network HP settlement, simultaneous local/remote attack attribution or a stable player-slot-to-network-peer mapping. Local Palico admission uses actual local slot checks, and monster-peer labels describe monster-origin contacts, not other human players. Unknown online sources must remain unqualified. [DS006, DS013, DS015, DS041]
