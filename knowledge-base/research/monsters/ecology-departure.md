# Ecology, area decisions and native travel

## State and decision matrix

Current area is the byte S+0x14C. The area-related state includes +0x1F1 request, +0x1F2 transition, +0x1F3 raw reason, +0x1F4 destination/sentinel and the request word at +0x200. +0x1EE is a script gate whose broader meaning is unknown. The decision dispatch at 0x0092C184 uses virtual +0x108. Across the 56 class neighborhoods this slot has 33 distinct entries. Their exact comparison structure, ordered shared helpers, assignments and 84 indexed exit records were inventoried.

| Raw reason | Shared entry | Bounded conditions and result |
| --- | --- | --- |
| 0 | 0x0092D4AC | Gate and 32-slot active/same-area scan, species exclusions, area/weight choice |
| 1 | 0x009277A4 | Current/max HP ratio threshold and area/state gate |
| 2 | 0x0092095C | +0x36C at most zero, or +0x34C zero and +0x378 greater than +0x370 |
| 3/4 | 0x0092BA50 | +0x374/+0x378 ordering, resource limits and eligible-record/area scans |
| 6 | 0x0091F670 | Raw state bit, different destination and accepting state predicate |
| 9 | 0x0091CFA0 | Iterate eligible external actors; best other-area candidate may publish |
| Special | 0x00935BD4 | Global scene gate and state checks; can write +0x1F1 while retaining old reason |

Each condition may return without writing a request. Return values have helper-specific meanings: several distinguish successful request from handled/suppressed state. The current reason can therefore predate the latest author. Raw reason codes have only bounded structural interpretations. Family 0x00743FD8 branches to 0x00746910 for raw 0x15/0x5B and 0x00746A6C for raw 0x16/0x5C; other members return zero. Entry 0x0085247C directly returns zero for its decision slot. This does not rule out other script-driven departures. (IS001–IS004, IS007, IS015)

## Residence parameters and threshold reproduction

Resource record +0x3C supplies scene/area parameter data. 0x0091C748 loads signed halfwords and converts them into floats at S+0x36C, +0x370 and +0x374. The accumulator at +0x378 grows by scaled owner update quantity on a bounded path and has a reset route. The reason-2 helper has both a nonpositive parameter branch and an elapsed-threshold branch.

A saved Najarala observation captured +0x36C=14400, +0x370=5400, +0x378=5871.162109375 and +0x34C=0. The second condition is true by about 471.162 while the first is false. The native wrapper returned one, request rose from zero to one, reason became two, and later area-request state targeted another area. This is a B-grade native runtime confirmation of the comparison and reason in a fixed sample. It does not recover a universal unit conversion, time-to-departure, or all other reasons behind Najarala movement. Earlier reason-zero attempts returned zero in bounded samples and a companion collector had a stride defect. The negative return sample does not establish that the reason-zero path is globally unreachable. (IS004, IS014, IS030)

## Script route provenance

The species decision authors a request that can later cause script changes. In a saved Rathian observation, program 0 entry 0 at relative offset 0x4F selected entry 0x18 through opcode 0x20. The entry 0x18 area-request opcode occurred at offset 0x34B. The interpreter called 0x0091F91C from the native opcode-3 dispatch at 0x0093936C. In mode 1 it consumed two operands and passed the route parameter into 0x00930D50 along with owner and current area. That native resolver determined destination and then published the transition if different from current area.

The same route operand 5 appeared in both Najarala and Rathian observations. In the traced Rathian path starting in area 5, native execution requested area 6, disproving a universal literal destination interpretation. The next command begins after the two operands, superseding an older overlong command extraction. Program table, cursor, opcode dispatch and return site must be matched in one observation. Inspecting a later gate state alone cannot recover which path selected the script earlier. (IS003, IS029)

Request, accepted transition, in-progress travel and arrival are distinct. Restoring request fields did not cancel an already accepted flight in the archived Rathian test. A private hold should therefore intercept a qualified decision or publication stage instead of relying on post hoc field restoration to cancel existing motion. Reason 2 was studied with exact threshold values, while all potential departure authors remain incompletely mapped. (IS014, IS015)

## Conventional route graph and historical Duel policies

The independent Duel T2 project inspected native EMD route data with distance rows at +0x38 and residence records at +0x44 in the owning data structure. The lookup uses the route chain including 0x00930D8C, 0x0067616C and 0x006780DC. Its offline atlas requires present source and destination records, diagonal zero and distance one before admitting a direct edge. The examined field set had 69 large selectors with route data, 1,375 source rooms and 3,092 directed edges. Two source rooms lacked a validated direct exit. In Primal Forest, Najarala's supported rooms included 1, 3, 4, 5 and 8. Rathian also had room 6. This demonstrates route constraints and species variation, while actual movement and arrival remain runtime questions.

The T2 atlas parsed 508 built-in records, including eight duplicates, and an additional archive of 154 checksum-checked entries. Its provenance did not authenticate every record as an official retail quest. It separated procedural layouts, adjacent waves and intruder alternatives from verified same-group pair candidates. Its 262 qualifying rows across 151 quests with a reachable field combination are offline route candidates rather than 262 observed encounters. The mod uses dynamic identities, defers a bounded residence branch, publishes one suitable native destination and applies an identity-specific reunion-avoidance timer. See [large-monster experiment history](aggro-experiments.md) for the policy and test scope. (IS035)
