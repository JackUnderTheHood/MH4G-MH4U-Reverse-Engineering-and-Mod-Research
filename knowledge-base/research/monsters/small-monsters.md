# Small monsters, native exits and retirement

## Roster and encounter classification

The December Q19 study reused the native JPN manager, O+0xE28 state base and 32 slot positions. It validated monster area S+0x14C against the hunter body +0x09. S+0x140, +0x143, +0x1C0, +0x1C2 and +0x1C4 qualify activity and identity. Current action tuple +0x1CA, selector0 type +0x278, observed target index +0x27E, alert phase +0x34C and signed HP +0x3E8 constrain the bounded Q19 policy. These are native field accesses interpreted under Q19's own admission rules.

The earlier pressure latch opens when a living large actor in the hunter's room reaches alert value 1, Type1 targeting and an in-range hunter index. Native warning phase 2 alone leaves the earlier gate closed. A native Najarala sample grounds the phase distinction. The pack rule exempts matching living small actors when all large actors are their pack leader; an unrelated large actor can lift the exemption.

| Leader | Small family |
| --- | --- |
| Gendrome 0x0D | Genprey 0x3B |
| Iodrome 0x0E | Ioprey 0x3C |
| Great Jaggi 0x0F | Jaggi 0x38, Jaggia 0x39 |
| Velocidrome 0x10 | Velociprey 0x3A |

This is mod policy tied to checked selector/resource mappings. The original preview covered 30 small-actor selectors, namely 0x32–0x4C plus 0x6A, 0x6D and 0x76. The JPN 1.1.12 release excluded Gargwa 0x32 from the managed small and large occupancy sets, yielding 29 managed selectors. Breakable and auxiliary actors are a separate classification problem. (IS036, IS037, IS039)

## Native scripts versus direct retirement

The installed resource audit decoded 1,406 command entries across the 30-selector inventory, counting shared scripts per selecting actor. The 29 managed selectors used 13 scripted entrances and 16 direct action entrances. Their 17 native dispatcher families include distinct terminal commands and continuation rules.

| Selectors | Exit entrance | Terminal group and ID |
| --- | --- | --- |
| 0x33 | Direct | 1/7 |
| 0x34–0x37 | Program 1 entry 0x15 | 2/0x17 |
| 0x38 | Program 0 entry 0x19 | 1/8 |
| 0x39 | Program 0 entry 0x0F | 1/0x0B |
| 0x3A–0x3C | Program 0 entry 0x12 | 2/0x17 |
| 0x3D | Direct | 3/0x1A |
| 0x3E | Program 0 entry 6 | 6/0x0F local fallback |
| 0x3F | Direct | 1/7 |
| 0x40 | Program 1 entry 9 | 2/0x10 |
| 0x41–0x42 | Direct | 1/0x0E |
| 0x43 | Direct | 1/0x0B |
| 0x44–0x47 | Direct | 3/0x0E |
| 0x48 | Direct | 1/0x0D |
| 0x49–0x4C | Direct | 6/6 |
| 0x6A | Program 0 entry 0x10 | 1/0x17 |
| 0x6D | Direct | 7/7 then 7/0x11 |
| 0x76 | Program 1 entry 9 | 2/0x0E |

Native opcode 0x03 exists in some, not all, selected command sets. Felyne/Melynx share one resource without that command in the checked scripts, while Delex and Cephalos have validated concrete-area routing branches. A resolved destination is stored in +0x201/+0x202; native publisher 0x00902258 can commit it to +0x14C. FE indicates off-map and FF unresolved in the relevant request protocol. A native crossing and a local retirement have separate endpoints, both of which can leave HP positive.

The native retirement writer at 0x008FE924 sets S+0x7984 to two. With finalization mode zero at +0x798A, dispatcher 0x008FC234 reaches the reason-one route in 0x0091EA24. The spawn record may then become state 4, take its native wait, and remove its roster entry via 0x0067AA18. A saved read-only Tigrex and Popo trace had both Popo visibly exit through native actions with request bytes unchanged and without the preview policy modifying them. The capture did not sample their completion flags or spawn records. (IS036, IS039)

## Interruption, repetition and actor replacement

JPN spawn record table 0x0108F6E0 contains 128 records of stride 0x80. Q19 matches owner, state, species, area and constructor key to a live retirement attempt, and uses a corresponding unpublished state-4 record to release waiting when the last large actor leaves or dies. The original lifetime assumption failed on observed Rhenoplos reuse: state and key survived retirement and re-publication, so an old NativeExit attempt prevented a second retreat. The test.2 correction clears the old attempt at native publication 0x00679AB0 and adds retirement tracking at 0x0091EC48. Positive-HP matching and explicit retirement provenance keep native kill wait behavior independent.

Linked Konchu use a distinct 6/6 through 6/7 and 0x0B/0x26 chain that can publish death mode 3; attached cases are excluded from the local attempt. Hermitaur initially restarted group 7 ID 7 instead of permitting continuation to ID 0x11. A later candidate recognizes that continuation and uses the existing buried retirement boundary 0x008E8310 only for a matching living attempt. These are native class-specific endpoints that changed the mod's retirement policy.

One historical Apceros hit left a stale transition flag and FE destination while ordinary actions resumed. Treating every set transition flag as continuing movement blocked retry. Corrected tests required evidence of a finished hard reaction, owned request and interrupted route before recovery; valid Type8 movement and genuine inter-area crossings remain recognized. The final saved sample showed two Apceros starting at 224 HP and retiring at 155 and 131 HP after repeated interruptions. Both retained native waits of 4,800 until the large actor reached zero HP; the next host sample 20 milliseconds later showed released waits. That is sampling interval, not a measured native release latency.

Release 1.1.12 replay covers 348 prior-progress cases, 870 predecessor/new-selector cases, 140 mixed interruption cases, 528 paired interruption cases and 2,340 scripted runs. Scripted runs reached script reselection or a native positive-HP retirement endpoint. The operator had representative gameplay evidence across 17 dispatcher families; unsampled variants and concrete route arrivals remain pending. The later Feedback policy broadens trigger to living same-area large actors and retains native entrance priority. It permits direct live retirement only after two separate qualified terminal admission rejections and does not count an interrupted attempt as rejection. Six linked regional fixtures covered revised behavior, while device behavior is open. (IS036, IS037, IS039)

## Related hunter-facing interfaces

Q20 cycles the player's native camera target via two HUD request bytes and native eligibility checks. Its candidate selection service at 0x00BE9AC4 uses native large-monster roster and state conditions, but the camera selection field at camera +0xED5 is a hunter-facing UI state. A historical JPN observation changed the camera target ID 0 to 1 after the expected input. The two-target cycle and replacement behavior were tested offline. These results do not identify internal monster attack ownership. Q21 bulk reward transfer acts on reward grids and save storage; it does not establish monster death/capture identity or HP-source attribution. (IS038)
